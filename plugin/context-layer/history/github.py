"""Copies pull requests and issues from GitHub into the database, with the person's own 'gh' sign-in. It only reads."""
import json
import re
import subprocess

from history import KEYS, clean, link_tickets, upsert


class SyncError(Exception):
    pass


def gh(path):
    try:
        done = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", timeout=60)
    except FileNotFoundError:
        raise SyncError("GitHub's 'gh' tool isn't installed. Install it and sign in with 'gh auth login'.")
    except subprocess.TimeoutExpired:
        raise SyncError("GitHub took too long to answer. Try again.")
    if done.returncode:
        raise SyncError(f"GitHub refused: {done.stderr.strip()[:300]}")
    return json.loads(done.stdout)


def pages(path, since, limit):
    """Newest first, until something that hasn't changed since the last time."""
    found = []
    for page in range(1, limit // 100 + 2):
        batch = gh(f"{path}&per_page=100&page={page}")
        fresh = [b for b in batch if b["updated_at"] > since]
        found += fresh
        if len(batch) < 100 or len(fresh) < len(batch) or len(found) >= limit:
            break
    return found[:limit]


def files_of(name, pull, clone):
    """From the local copy if the merge is there, which costs no request. Otherwise from GitHub."""
    commit = pull.get("merge_commit_sha")
    if clone and commit and pull["merged_at"]:
        done = subprocess.run(["git", "-C", str(clone), "-c", "core.quotePath=false", "diff", "--no-renames", "--numstat", "-z", f"{commit}^1", commit], capture_output=True, timeout=30)
        if not done.returncode:
            rows = [r.split("\t", 2) for r in done.stdout.decode(errors="replace").split("\0") if r]
            return [(path, int(a) if a.isdigit() else 0, int(r) if r.isdigit() else 0) for a, r, path in rows]
    found = []
    for page in range(1, 4):
        batch = gh(f"repos/{name}/pulls/{pull['number']}/files?per_page=100&page={page}")
        for f in batch:
            found.append((f["filename"], f["additions"], f["deletions"]))
            if f.get("previous_filename"):
                found.append((f["previous_filename"], 0, 0))
        if len(batch) < 100:
            break
    return found


def sync(db, name, clone=None, limit=300, tickets=True, patterns=(), again=False):
    """Everything new or changed in one repository. 'again' reads everything once more, such as after changing how tickets are linked."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", name):
        raise SyncError(f"'{name}' isn't a GitHub repository. Give it as owner/name.")
    row = db.rows("SELECT max(updated) FROM pull_requests WHERE repository = ?", name.lower())
    since = "" if again else row[0][0] or ""
    issues = [i for i in pages(f"repos/{name}/issues?state=all&sort=updated&direction=desc", since, limit) if "pull_request" not in i] if tickets else []
    pulls = [(p, files_of(name, p, clone)) for p in pages(f"repos/{name}/pulls?state=all&sort=updated&direction=desc", since, limit)]
    with db.writing() as link:
        for issue in issues:
            upsert(link, "tickets", ("source", "key"), {"source": f"github:{name.lower()}", "key": str(issue["number"]), "title": clean(issue["title"]),
                                                        "status": issue["state"], "link": issue["html_url"]})
        for pull, files in pulls:
            number = upsert(link, "pull_requests", ("repository", "number"), {
                "repository": name.lower(), "number": pull["number"], "title": clean(pull["title"]), "author": (pull["user"] or {}).get("login", ""),
                "state": "merged" if pull["merged_at"] else pull["state"], "opened": pull["created_at"], "merged": pull["merged_at"] or "", "updated": pull["updated_at"],
                "link": pull["html_url"], "branch": pull["head"]["ref"], "commit_id": pull["merge_commit_sha"] if pull["merged_at"] else pull["head"]["sha"]})
            link.execute("DELETE FROM changed_files WHERE pull_request_id = ?", (number,))
            link.executemany("INSERT OR IGNORE INTO changed_files VALUES (?, ?, ?, ?)", [(number, *f) for f in files])
            places = {"branch": pull["head"]["ref"], "title": pull["title"], "description": pull["body"]}
            link_tickets(link, number, name.lower(), places, patterns or KEYS)
    return {"repository": name, "pull_requests": len(pulls), "tickets": len(issues), "more": len(pulls) >= limit}

