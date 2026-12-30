"""The ten phases of a change, and the proof each one needs.

The current phase is never stored. It's worked out from the saved proof, so it can't say more than the proof does.
Whoever calls this makes sure 'by' and the commits are true. This module can't see who pressed yes.
"""
import json
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "context-layer/database"))
from database import Database  # noqa: E402,F401

TOPICS = ("correctness", "privacy", "security", "reliability", "performance", "clean_code")
RATINGS = ("low", "medium", "high")
OUTCOMES = ("passed", "failed", "could not run", "needs a look")


class Phase(NamedTuple):
    name: str
    by: str  # Who the proof comes from.
    needs: tuple  # What the proof must say.
    code: bool = False  # Only counts for the exact commits it was saved for.
    can_fail: bool = False  # A failure sends the change back to Build.
    built: bool = True
    may: tuple = ()  # What it can also say.


PHASES = (
    Phase("Request", "person", ("request",)),
    Phase("Understand", "builder", ("found", "sources", "not_seen"), may=("related",)),
    Phase("Plan", "person", ("goal", "done_when", "plan", "files", "edge_cases", "tests", "undo", "rating"), may=("reasons",)),
    Phase("Build", "builder", ("summary", "extra_files"), code=True),
    Phase("Test", "script", ("checks",), code=True, can_fail=True),
    Phase("Review", "reviewer", (*TOPICS, "untested", "summary", "confidence"), code=True, can_fail=True, may=("answers", "proof")),
    Phase("Classify", "script", ("rating", "reasons"), code=True, may=("extra_testing", "could_merge_alone")),
    Phase("Hand over", "person", ("decision", "reason"), code=True, can_fail=True, may=("call", "rating")),
    Phase("Release", "", (), built=False),
    Phase("Monitor", "", (), built=False),
)
NAMES = [p.name for p in PHASES]
BUILT = [p for p in PHASES if p.built]


class PhaseError(Exception):
    """The change can't move on. The message says what's missing."""


def start(db, title, branches):
    """A new change. 'branches' gives its branch in each repository."""
    if not title.strip() or not branches:
        raise PhaseError("A change needs a title and at least one repository.")
    with db.writing() as link:
        for repository, branch in branches.items():
            if link.execute("SELECT 1 FROM change_repositories WHERE repository = ? AND branch = ?", (repository, branch)).fetchone():
                raise PhaseError(f"'{branch}' in {repository} already belongs to a change. Pick a new branch.")
        change = link.execute("INSERT INTO changes (title) VALUES (?)", (title,)).lastrowid
        link.executemany("INSERT INTO change_repositories (change_id, repository, branch) VALUES (?, ?, ?)", [(change, r, b) for r, b in branches.items()])
    return change


def counted(db, change, commits):
    """The proof that counts right now, by phase, up to the first phase that has none."""
    latest = {row["phase"]: row for row in db.rows(
        "SELECT * FROM proof WHERE id IN (SELECT max(id) FROM proof WHERE change_id = ? GROUP BY phase)", change)}
    failed = max((row["id"] for row in latest.values() if row["result"] == "failed"), default=0)
    found, before = {}, 0
    for phase in BUILT:
        row = latest.get(phase.name)
        if not row or row["result"] == "failed" or row["id"] < before:  # Something earlier was done again since.
            break
        if phase.code and (json.loads(row["commits"]) != commits or phase.name == "Build" and row["id"] < failed):
            break
        found[phase.name], before = row, row["id"]
    return found


def current(db, change, commits):
    """The phase this change is in, or None once it has been handed over. Release and Monitor don't exist yet."""
    known(db, change, commits)
    done = counted(db, change, commits)
    return next((p.name for p in BUILT if p.name not in done), None)


def missing(db, change, commits):
    """The phases that still need proof before there can be a pull request."""
    known(db, change, commits)
    done = counted(db, change, commits)
    return [p.name for p in BUILT if p.name != "Hand over" and p.name not in done]


def save(db, change, phase, by, content, commits, result="passed"):
    """Save proof for a phase. Any earlier phase can be done again, but none can be skipped."""
    if phase not in NAMES:
        raise PhaseError(f"There is no phase called '{phase}'.")
    spec = PHASES[NAMES.index(phase)]
    if not spec.built:
        raise PhaseError(f"{phase} isn't built yet.")
    if by != spec.by:
        raise PhaseError(f"Proof for {phase} comes from the {spec.by}, not the {by}.")
    if result not in ("passed", "failed") or result == "failed" and not spec.can_fail:
        raise PhaseError(f"{phase} can't be saved as '{result}'.")
    check(spec, content, result)
    with db.writing() as link:
        now = current(db, change, commits)
        if now and NAMES.index(now) < NAMES.index(phase):
            raise PhaseError(f"{phase} can't start yet: {now} has no proof that counts for this version.")
        link.execute("INSERT INTO proof (change_id, phase, result, saved_by, commits, content) VALUES (?, ?, ?, ?, ?, ?)",
                     (change, phase, result, by, json.dumps(commits, sort_keys=True), json.dumps(content, ensure_ascii=False)))
        return current(db, change, commits)


def known(db, change, commits):
    repositories = {row["repository"] for row in db.rows("SELECT repository FROM change_repositories WHERE change_id = ?", change)}
    if not repositories:
        raise PhaseError(f"There is no change {change}.")
    if set(commits) != repositories or not all(commits.values()):
        raise PhaseError(f"Give the newest commit of each of its repositories: {', '.join(sorted(repositories))}.")


def check(spec, content, result):
    """Whether the proof says everything its phase needs. It can't tell whether what it says is right."""
    unknown = set(content) - set(spec.needs) - set(spec.may)
    empty = [need for need in spec.needs if not filled(content.get(need))]
    if unknown or empty:
        raise PhaseError(f"Proof for {spec.name} " + "; ".join(
            [f"says nothing about {', '.join(empty)}"] * bool(empty) + [f"has unknown parts: {', '.join(sorted(unknown))}"] * bool(unknown)) + ".")
    if "rating" in spec.needs and content["rating"] not in RATINGS:
        raise PhaseError(f"The rating is one of {', '.join(RATINGS)}.")
    if spec.name == "Test":
        checks = content["checks"]
        if not isinstance(checks, list) or not all(isinstance(c, dict) and filled(c.get("name")) and c.get("outcome") in OUTCOMES
                                                   and filled(c.get("proof")) for c in checks):
            raise PhaseError(f"Each check needs a name, an outcome ({', '.join(OUTCOMES)}) and its proof, or why it couldn't run.")
        outcomes = [c["outcome"] for c in checks]
        if result == "passed" and ("failed" in outcomes or "passed" not in outcomes):
            raise PhaseError("Test can't pass with a failed check, or with none that ran.")


def filled(value):
    return bool(value.strip() if isinstance(value, str) else value)


def overview(db, change, commits):
    """Every phase and where it stands, for a person to read."""
    now, done = current(db, change, commits), counted(db, change, commits)
    return [(p.name, "to do, not built yet" if not p.built else "done" if p.name in done else "now" if p.name == now else "not started")
            for p in PHASES]
