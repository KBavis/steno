"""One change on its way from a request to a decision, read from the organization's database.

The tools in tools.py write it. The gates in gate.py only read it, apart from noting that a pull request was opened.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for part in ("guardrails/permissions", "guardrails/phases", "guardrails/classification", "context-layer/database", "context-layer/tools", "context-layer/history"):
    sys.path.insert(0, str(ROOT / part))
import facts  # noqa: E402
import phases  # noqa: E402
from database import Database  # noqa: E402
from settings import Settings, tidy  # noqa: E402

MAIN = ("main", "master", "trunk")
STUCK = 3  # Failures since the person's last yes, before they decide how to go on.


def git(folder, *args):
    try:
        done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def top(path):
    """The repository a file is in, or None. The file and its folders may not exist yet."""
    path = Path(path)
    while not path.is_dir():
        path = path.parent
    found = git(path, "rev-parse", "--show-toplevel")
    return Path(found) if found else None


def shared(repo):
    """The .git folder that a repository and all its worktrees have in common."""
    return Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))


def name_of(repo):
    """The same for every clone and worktree of a repository."""
    return tidy(git(repo, "remote", "get-url", "origin")) or shared(repo).parent.name.lower()


def branch_of(repo):
    return git(repo, "symbolic-ref", "--short", "HEAD")


def base_of(repo, branch):
    """The commit this branch started from, on the main branch."""
    head = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    for main in [head, *(f"origin/{m}" for m in MAIN), *MAIN]:
        found = main and git(repo, "merge-base", main, f"refs/heads/{branch}")
        if found:
            return found
    return ""


def home_for(repo=None):
    """Where the database and the proof are kept: the organization's folder, or else the repository's own .git."""
    org = Settings().folder
    return org / "gates" if org and org.is_dir() else shared(repo) / "steno" if repo else None


def listed():
    return Settings().every("risky-files")


class Change:
    def __init__(self, home, db, row):
        self.home, self.db, self.id, self.title = home, db, row["id"], row["title"]
        self.places = {r["repository"]: r for r in db.rows("SELECT * FROM change_repositories WHERE change_id = ? ORDER BY repository", self.id)}

    @classmethod
    def look(cls, home, query, *values):
        """Every change a query finds. Never makes a database that isn't there."""
        if not home or not (home / "steno.db").is_file():
            return []
        db = Database(home / "steno.db")
        return [cls(home, db, row) for row in db.rows(query, *values)]

    @classmethod
    def find(cls, repo, branch):
        found = cls.look(home_for(repo), "SELECT c.* FROM changes c JOIN change_repositories r ON r.change_id = c.id "
                         "WHERE r.repository = ? AND r.branch = ?", name_of(repo), branch)
        return found[0] if found else None

    @classmethod
    def get(cls, home, number):
        found = cls.look(home, "SELECT * FROM changes WHERE id = ?", number)
        return found[0] if found else None

    @classmethod
    def open(cls, home):
        return cls.look(home, "SELECT * FROM changes WHERE closed = '' ORDER BY id")

    def value(self, name):
        return self.db.rows(f"SELECT {name} FROM changes WHERE id = ?", self.id)[0][0]

    def set(self, **values):
        with self.db.writing() as link:
            for name, value in values.items():
                link.execute(f"UPDATE changes SET {name} = ? WHERE id = ?", (value, self.id))

    # Facts from git

    def tips(self):
        """The newest commit of each repository. A branch that's gone after a merge keeps the last one with proof."""
        last = self.db.rows("SELECT commits FROM proof WHERE change_id = ? ORDER BY id DESC LIMIT 1", self.id)
        last = json.loads(last[0]["commits"]) if last else {}
        return {name: git(p["path"], "rev-parse", "--verify", "-q", f"refs/heads/{p['branch']}") or last.get(name) or "no branch yet"
                for name, p in self.places.items()}

    def base(self, name):
        return base_of(self.places[name]["path"], self.places[name]["branch"])

    def files(self):
        """Every changed file, by repository."""
        found = {}
        for name, tip in self.tips().items():
            base = self.base(name)
            if not base:
                raise facts.FactsError(f"There is no '{self.places[name]['branch']}' branch with a commit in {name}.")
            found[name] = facts.changed(self.places[name]["path"], base, tip)
        return found

    # Where it stands

    @property
    def phase(self):
        return phases.current(self.db, self.id, self.tips())

    def proof(self, phase):
        """What the proof that counts says, or nothing."""
        row = phases.counted(self.db, self.id, self.tips()).get(phase)
        return json.loads(row["content"]) if row else None

    def failures(self):
        """Failed phases since the person last agreed."""
        return self.db.rows("SELECT count(*) FROM proof WHERE change_id = ? AND result = 'failed' AND id > "
                            "coalesce((SELECT max(id) FROM proof WHERE change_id = ? AND phase = 'Plan'), 0)", self.id, self.id)[0][0]

    def stop_editing(self, repository=None, path=None):
        """Why this can't be changed now, or nothing."""
        if self.value("closed"):
            return f"the change on this branch was {self.value('closed')}. Start a new one on its own branch, with 'request'."
        plan = self.proof("Plan")
        if not plan:
            return f"change {self.id} is still in {self.phase}. Nothing is built until the person agrees to the plan, with 'agree'."
        if self.failures() >= STUCK:
            return (f"{self.failures()} checks have failed since the person agreed. Stop, tell them what keeps failing and what you "
                    "recommend, then ask with 'agree' how to go on.")
        named = [f.partition(": ")[2] for f in plan["files"] if f.partition(": ")[0] == repository]
        danger = path and path not in named and plan["rating"] != "high" and \
            facts.by_path(path, listed()) & {"access", "database", "infrastructure", "listed file"}
        if danger:
            return f"{path} is a dangerous place ({', '.join(sorted(danger))}) and the plan didn't name it. Ask again with 'agree', and name it."
        return ""

    def stop_pull_request(self):
        """Why there can't be a pull request yet, or nothing."""
        missing = phases.missing(self.db, self.id, self.tips())
        return f"change {self.id} still needs proof for: {', '.join(missing)}, for its newest commit." if missing else ""
