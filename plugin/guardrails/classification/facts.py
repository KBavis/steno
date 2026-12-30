"""Facts about a change, read from the change itself and never from an agent's description of it.

A script only sees what files and lines show. When it can't tell, a file gets no kind, and the reviewer's questions decide.
"""
import ast
import fnmatch
import json
import re
import subprocess

ACCESS = re.compile(r"(auth(?!ors?([^a-z]|$))|login|logout|signin|signup|session|permission|password|credential|oauth|jwt|polic(y|ies)|(^|[^a-z])(roles?|acl)([^a-z]|$)|csrf|cors)", re.I)
DATABASE = re.compile(r"(^|/)(migrations?|migrate)/|\.sql$|(^|/)(schema|structure)\.(rb|prisma|sql|graphql)$", re.I)
TABLES = re.compile(r"\b(create|alter|drop|rename|truncate)\s+(table|index|column|type|view)\b", re.I)
# Code that describes a table, in frameworks where the database follows from it.
MODELS = re.compile(r"@(Entity|Table|Column|JoinColumn|ManyToOne|OneToMany)\b|\b(mapped_column|create_table|add_column|remove_column)\b|\bmodels\.\w+Field\("
                    r"|^\s*schema\s+\"\w+\"\s+do|^\s*field[ (]:\w+,\s*(:|\{|Ecto)|\b(create|alter|drop) table\(")
INFRASTRUCTURE = re.compile(r"(^|/)(Dockerfile[^/]*|Jenkinsfile[^/]*|Procfile|docker-compose[^/]*|compose\.ya?ml|cdk\.json|serverless\.ya?ml|fly\.toml|nginx[^/]*)$"
                            r"|(^|/)(\.github/workflows|\.circleci|terraform|k8s|kubernetes|helm|infra|infrastructure|cdk|deploy)/|\.(tf|tfvars)$|(^|/)\.gitlab-ci\.yml$")
MANIFEST = re.compile(r"(^|/)(package\.json|mix\.exs|go\.mod|requirements[^/]*\.txt|pyproject\.toml|Pipfile|Gemfile|Cargo\.toml|pom\.xml|build\.gradle(\.kts)?|composer\.json)$")
LOCK = re.compile(r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|mix\.lock|go\.sum|poetry\.lock|uv\.lock|Pipfile\.lock|Gemfile\.lock|Cargo\.lock|composer\.lock)$")
TEST = re.compile(r"(^|/)(tests?|spec|__tests__)/|(^|/)test_[^/]+\.py$|[._-](test|spec)s?\.[^/]+$|(Test|Tests|Spec)\.(java|kt|scala|swift|cs)$")
PAGE = re.compile(r"(^|/)(README|CHANGELOG|CONTRIBUTING|LICENSE)[^/]*$|^docs/.*\.(md|txt|rst|adoc|png|jpe?g|gif)$", re.I)
LOGGING = re.compile(r"\b(log(ger|ging)?|console|slog|zap)\s*\.\s*\w+\s*\(|\bLogger\.\w+", re.I)
# A version, as opposed to the name of a library.
VERSION = re.compile(r"[\s\"'<>=~^]*v?\d[\w.+-]*")


class FactsError(Exception):
    pass


def git(repo, *args):
    done = subprocess.run(["git", "-C", str(repo), "-c", "core.quotePath=false", *args], capture_output=True, timeout=30)
    if done.returncode:
        raise FactsError(done.stderr.decode(errors="replace").strip() or f"git {args[0]} failed")
    return done.stdout.decode(errors="replace")


def changed(repo, base, tip):
    """Every changed file: its path, whether it was added, changed or deleted, and its lines."""
    parts = git(repo, "diff", "--no-ext-diff", "--no-renames", "--name-status", "-z", base, tip).split("\0")
    files = []
    for status, path in zip(parts[::2], parts[1::2]):
        text = git(repo, "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "-U0", "--no-color", base, tip, "--", f":(top,literal){path}")
        body = re.split(r"^@@.*$", text, flags=re.M)[1:]
        lines = [line for part in body for line in part.splitlines()]
        files.append({"path": path, "status": status[0], "added": [x[1:] for x in lines if x.startswith("+")],
                      "removed": [x[1:] for x in lines if x.startswith("-")], "plain": bool(body), "binary": not body and "\nBinary files " in text})
    return files


def names(lines):
    """What's left of dependency lines once versions are gone, so an update can be told from something new."""
    return {re.sub(r"[\s\"',;()]+", " ", VERSION.sub(" ", line)).strip() for line in lines} - {""}


def same_program(repo, base, tip, path):
    """True only when it can be proven. For now that's Python."""
    if not path.endswith(".py"):
        return False
    try:
        return ast.dump(ast.parse(git(repo, "show", f"{base}:{path}"))) == ast.dump(ast.parse(git(repo, "show", f"{tip}:{path}")))
    except (SyntaxError, ValueError, FactsError, RecursionError):
        return False


def by_path(path, listed=()):
    """What the name alone gives away. Used on a plan, before there is any code."""
    checks = (("listed file", matches(path, listed)), ("access", ACCESS.search(path)), ("database", DATABASE.search(path)),
              ("infrastructure", INFRASTRUCTURE.search(path)), ("library update", MANIFEST.search(path) or LOCK.search(path)))
    return {name for name, found in checks if found}


def kinds(repo, base, tip, file, listed=()):
    path, lines = file["path"], file["added"] + file["removed"]
    if matches(path, listed):
        return {"listed file"}
    if file["status"] in "AM" and file["plain"]:
        if TEST.search(path) and not file["removed"]:
            return {"added tests"}
        if file["status"] == "M" and same_program(repo, base, tip, path):
            return {"formatting"}
    if PAGE.search(path) and not TEST.search(path):
        return {"documentation"}
    if TEST.search(path):
        return {"removed test"}
    found = by_path(path)
    if any(TABLES.search(line) or MODELS.search(line) for line in lines):
        found.add("database")
    if MANIFEST.search(path) and names(file["added"]) - names(file["removed"]):
        found = found - {"library update"} | {"new library"}
    if any(LOGGING.search(line) for line in lines):
        found.add("logging")
    return found


def matches(path, patterns):
    """A pattern without a slash matches a name anywhere. One ending in a slash matches everything inside."""
    path = "/" + path.lstrip("/")
    return any(fnmatch.fnmatchcase(path, "*/" + p.lstrip("/") + ("*" if p.endswith("/") else "")) for p in patterns)


def areas_of(db, repository, path):
    """The areas a file is in, with their worst outcome and past incidents."""
    found = {r["area"] for r in db.rows("SELECT area, pattern FROM area_files WHERE repository = ?", repository)
             if matches(path, [r["pattern"]])}
    return [{**dict(db.rows("SELECT * FROM areas WHERE name = ?", name)[0]),
             "incidents": [r["title"] for r in db.rows("SELECT title FROM incidents WHERE area = ? ORDER BY id", name)]}
            for name in sorted(found)]


def collect(db, repository, repo, base, tip, listed=()):
    """One entry per changed file: its kinds, and the areas it's in."""
    return [{"file": f["path"], "kinds": sorted(kinds(repo, base, tip, f, listed)), "areas": areas_of(db, repository, f["path"])}
            for f in changed(repo, base, tip)]


def planned(db, repository, paths, listed=()):
    """The same for files a plan names."""
    return [{"file": p, "kinds": sorted(by_path(p, listed)), "areas": areas_of(db, repository, p)} for p in paths]


if __name__ == "__main__":  # facts.py <repo> <base> <tip>: the facts without an area map, for trying it on past changes.
    import sys
    for entry in changed(*sys.argv[1:4]):
        print(json.dumps({"file": entry["path"], "kinds": sorted(kinds(*sys.argv[1:4], entry))}))
