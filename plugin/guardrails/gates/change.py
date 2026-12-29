"""One change on its way from a request to a pull request: what was agreed, how its checks went, and its phase.

Kept as one small file per repository and branch, so an agreement never carries over to other work.
The tools in tools.py write it. The gates in gate.py only read it, apart from noting that a pull request was opened.
"""
import datetime
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for part in ("guardrails/permissions", "context-layer/tools"):
    sys.path.insert(0, str(ROOT / part))
from settings import Settings, tidy  # noqa: E402

PHASES = ("Build", "Check", "Decide")
MAIN = ("main", "master", "trunk")
ALWAYS = ("privacy", "security", "reliability", "performance")  # Every check says something about each.
STUCK = 3  # Failed checks in a row before a person decides how to go on.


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


def folder_for(repo):
    org = Settings().folder
    return org / "gates" if org and org.is_dir() else shared(repo) / "steno"


def file_for(repo, branch):
    key = f"{name_of(repo)}@{branch}"
    readable = re.sub(r"[^\w.-]+", "-", key)[:80]
    return folder_for(repo) / f"{readable}-{hashlib.sha256(key.encode()).hexdigest()[:8]}.json"


class Change:
    def __init__(self, path, data):
        self.file, self.data = Path(path), data

    @classmethod
    def find(cls, repo, branch):
        path = file_for(repo, branch)
        return cls(path, json.loads(path.read_text(encoding="utf-8"))) if path.is_file() else None

    @classmethod
    def new(cls, repo, branch, title):
        return cls(file_for(repo, branch), {
            "title": title, "repo": name_of(repo), "path": str(repo), "branch": branch, "phase": "Build",
            "agreed": [], "rounds": [], "failed": 0, "needs_you": "", "pull_request": False, "done": False})

    def __getattr__(self, name):
        try:
            return self.__dict__["data"][name]
        except KeyError:
            raise AttributeError(name)

    def save(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.data["updated"] = datetime.datetime.now().isoformat(timespec="minutes")
        temp = self.file.with_suffix(f".{os.getpid()}.tmp")
        temp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, self.file)

    # Facts from git

    def tip(self):
        return git(self.path, "rev-parse", "--verify", "-q", f"refs/heads/{self.branch}")

    def base(self):
        """The commit this branch started from, on the main branch."""
        head = git(self.path, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
        for main in [head, *(f"origin/{m}" for m in MAIN), *MAIN]:
            found = main and git(self.path, "merge-base", main, f"refs/heads/{self.branch}")
            if found:
                return found
        return ""

    def risky_files(self):
        """The changed files on the organization's risky list."""
        base = self.base()
        changed = git(self.path, "-c", "core.quotePath=false", "diff", "--name-only", "--no-renames", base, self.tip()) if base else ""
        return [f for f in changed.splitlines() if is_risky(f)]

    # Rules

    @property
    def risk(self):
        """What the person agreed to: simple, risky, unclear, or nothing yet."""
        return self.agreed[-1]["risk"] if self.agreed else ""

    def stop_editing(self, path=None):
        """Why this file can't be changed now, or nothing."""
        if not self.agreed:
            return "nobody has agreed to this change yet. Play it back, then ask with the 'agree' tool."
        if self.failed >= STUCK:
            return (f"{self.failed} checks in a row have failed. Stop, tell the person what keeps failing and what you "
                    "recommend, then ask with the 'agree' tool how to go on.")
        if path and self.risk != "risky" and is_risky(path):
            return f"{path} is on the risky list, and this change was agreed as simple. Ask again with 'agree', as risky."
        return ""

    def stop_pull_request(self):
        """Why there can't be a pull request yet, or nothing."""
        if not self.agreed:
            return "nobody has agreed to this change yet. Ask with the 'agree' tool."
        if not self.rounds:
            return "it hasn't been checked. Start the 'checker' agent."
        last = self.rounds[-1]
        if last["result"] != "passed":
            return "its last check failed. Fix the problem and have it checked again."
        missing = [part for part in (*ALWAYS, "untested") if not last.get(part)]
        if missing:
            return f"its check says nothing about {', '.join(missing)}. Have it checked again."
        if last["commit"] != self.tip():
            return "it changed after its last check. Have the newest commit checked."
        if self.risk != "risky" and (last["risk"] == "risky" or self.risky_files()):
            return "it turned out to be risky, and the person agreed to it as simple. Ask again with 'agree', as risky."
        return ""


def is_risky(path):
    path = "/" + str(path).lstrip("/")
    for pattern in Settings().every("risky-files"):
        full = "*/" + pattern.lstrip("/") + ("*" if pattern.endswith("/") else "")
        if fnmatch.fnmatch(path, full):
            return True
    return False


def every(folder):
    """All the changes saved in one folder, oldest first."""
    found = []
    for path in sorted(Path(folder).glob("*.json")) if Path(folder).is_dir() else []:
        try:
            found.append(Change(path, json.loads(path.read_text(encoding="utf-8"))))
        except ValueError:
            continue
    return sorted(found, key=lambda c: c.data.get("updated", ""))
