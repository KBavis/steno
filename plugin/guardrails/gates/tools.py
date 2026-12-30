"""The tools that move a change through its phases. Claude Code asks the person before 'agree' and 'hand_over' run, and only
the checker agent may use 'start_review' and 'finish_review' (see gate.py)."""
import os
import re
import shlex
from pathlib import Path

from change import MAIN, STUCK, Change, base_of, facts, git, home_for, listed, name_of, phases, top
from database import Database
from history import related
from decide import RATINGS, RuleError, decide, questions
from phases import TOPICS, PhaseError
from scan import scan
from settings import Settings
from store import StoreError

TEXT = {"type": "string"}
CHANGE = {"type": "integer", "description": "The change's number, from 'request'"}
LIST = {"type": "array", "items": TEXT}
REASONS = {"type": "object", "additionalProperties": TEXT}
WHERE = {"repo": {**TEXT, "description": "Full path of the repository"}, "branch": TEXT}
RUN = Path(__file__).resolve().parents[2] / "agentic-sdlc/change/run-check.sh"


def tool(name, description, properties, *required):
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": list(required), "additionalProperties": False}}


TOOLS = [
    tool("request", "Phase 1. Save what the person asked for, before looking into it. Gives the change its number.",
         {"request": {**TEXT, "description": "Their own words, unedited"}, "title": TEXT,
          "repos": {**LIST, "minItems": 1, "description": "Full path of each repository it will probably change"},
          "branch": {**TEXT, "description": "A new branch for it, the same name in each repository"}}, "request", "title", "repos", "branch"),
    tool("understand", "Phase 2. Save what you found out. Returns what Steno knows about the files, and a first rating.",
         {"change": CHANGE, "found": {**TEXT, "description": "What the change touches, what depends on that, and any conflict with a rule or past decision"},
          "sources": {**TEXT, "description": "Where you saw it: files, entries, links"},
          "not_seen": {**TEXT, "description": "What you couldn't see or don't know, or 'nothing'"},
          "files": {**LIST, "minItems": 1, "description": "Files you expect to change, from the top of the repository. With several repositories: 'owner/name: path'"},
          "ticket": {**TEXT, "description": "The key of the ticket it belongs to, if there is one in 'history'"}},
         "change", "found", "sources", "not_seen", "files"),
    tool("agree", "Phase 3. Ask the person to agree to the plan. They see it and press yes. Nothing can be edited before that. "
         "Use it again if the plan changes.",
         {"change": CHANGE, "goal": {**TEXT, "description": "What you think they want, in a sentence or two"},
          "done_when": {**TEXT, "description": "Results someone could observe"},
          "plan": {**TEXT, "description": "One or two lines for a simple change. More when more can go wrong, with what you're leaving alone and assuming"},
          "files": {**LIST, "minItems": 1, "description": "Every file it will change, written as in 'understand'"},
          "edge_cases": {**TEXT, "description": "Or why there are none"}, "tests": {**TEXT, "description": "How each result will be proven"},
          "undo": {**TEXT, "description": "How to undo it, and what that can't fix"}},
         "change", "goal", "done_when", "plan", "files", "edge_cases", "tests", "undo"),
    tool("built", "Phase 4. Save that the newest commit is ready to test. Says which checks are needed and how to run them.",
         {"change": CHANGE, "summary": {**TEXT, "description": "What you built, in a few lines"},
          "extra_files": {**REASONS, "description": "Why each changed file that the plan didn't name was needed"}}, "change", "summary"),
    tool("tested", "Phase 5. Read the saved checks of the newest commit, and look for keys and personal data in it.",
         {"change": CHANGE, "could_not_run": {**REASONS, "description": "Each needed check that couldn't run, and why"}}, "change"),
    tool("start_review", "Phase 6, only for the checker agent. Gives what was agreed, the commits to compare, and the questions to answer.", WHERE, "repo", "branch"),
    tool("finish_review", "Phase 6, only for the checker agent. Saves the review. If it passed, the rules then rate the change (phase 7).",
         {**WHERE, "commit": {**TEXT, "description": "The full id of the commit you reviewed"}, "result": {"enum": ["passed", "failed"]},
          **{t: {**TEXT, "description": f"One line on {t.replace('_', ' ')}: what you considered, and why it does or doesn't apply"} for t in TOPICS},
          "untested": {**TEXT, "description": "What couldn't be tested, and how to check it. 'nothing' if everything was"},
          "confidence": {**TEXT, "description": "high, medium or low, as checker.md defines it, and what that rests on"},
          "summary": {**TEXT, "description": "Each promised result and its proof, what you tried, and problems found"},
          "answers": {"type": "object", "description": "For each question from 'start_review'", "additionalProperties": {
              "type": "object", "properties": {"answer": {"enum": ["yes", "no", "unsure"]}, "why": TEXT}, "required": ["answer", "why"]}}},
         "repo", "branch", "commit", "result", *TOPICS, "untested", "confidence", "summary"),
    tool("hand_over", "Phase 8. Save what the person decided, in their words. They confirm it. Dropping works in any phase.",
         {"change": CHANGE, "decision": {"enum": ["merged", "sent back", "dropped"]}, "reason": {**TEXT, "description": "Theirs, not yours"},
          "call": {"enum": list(RATINGS), "description": "How closely THEY think it needed looking at. Ask before showing Steno's rating"}}, "change", "decision", "reason"),
    tool("status", "Where changes stand. With no input, every open one. With a change, all its phases. Set needs_you when you stop to ask.",
         {"change": CHANGE, "needs_you": {**TEXT, "description": "What you need from the person, or empty once it's answered"}}),
]


# Finding things

def repository(path):
    repo = top(path) if Path(path).is_absolute() else None
    if not repo:
        raise StoreError(f"'{path}' isn't the full path of a git repository.")
    return repo


HOMES = []  # Without an organization folder: the repositories this session has worked in.


def homes():
    return list(dict.fromkeys(h for h in [home_for(top(os.getcwd())), *HOMES] if h))


def one(number):
    change = next(filter(None, (Change.get(home, number) for home in homes())), None)
    if not change:
        raise StoreError(f"There is no change {number} here." + ("" if Settings().folder else " Without an organization folder, work from the repository itself."))
    if change.value("closed"):
        raise StoreError(f"Change {number} was {change.value('closed')}. Start a new one with 'request'.")
    return change


def save(change, phase, content, result="passed"):
    by = next(p.by for p in phases.PHASES if p.name == phase)
    return phases.save(change.db, change.id, phase, by, content, change.tips(), result)


def named(change, files):
    """The files by repository, always written 'owner/name: path'."""
    found = {name: [] for name in change.places}
    for file in files:
        name, colon, path = file.partition(": ")
        name, path = (name, path) if colon else (next(iter(found)), file)
        if name not in found or not colon and len(found) > 1:
            raise StoreError(f"Write '{file}' as 'owner/name: path', with one of: {', '.join(found)}.")
        path = os.path.normpath(path.strip())
        if path.startswith(("/", "..")):
            raise StoreError(f"Give '{file}' from the top of its repository.")
        found[name].append(path)
    return found


def first_rating(change, files):
    found = [entry for name, paths in named(change, files).items() for entry in facts.planned(change.db, name, paths, listed())]
    return found, decide(found)


def folder(change, name, step):
    """Where proof is saved: outside every repository's own files, in a folder for each change."""
    slug = re.sub(r"[^\w.-]+", "-", f"{change.id}-{change.title}".lower())[:60].strip("-.")
    return change.home / f"{slug}.evidence" / re.sub(r"[^\w.-]+", "-", name) / step


def logs(place, commit):
    """What run-check.sh saved for one commit with nothing uncommitted: (step, command, exit code)."""
    found = []
    for log in sorted(Path(place).glob("*.log"), key=lambda p: p.stat().st_mtime_ns):
        text = log.read_text(encoding="utf-8", errors="replace")
        head = re.match(r"command: (.*)\ncommit:  (.*)\n", text)
        end = re.search(r"^exit code: (\d+)\s*\Z", text, re.M)
        if head and head[2] == commit:
            found.append((log.stem, " ".join(shlex.split(head[1])), int(end[1]) if end else None))
    return found


# The phases

def request(request, title, repos, branch):
    places = [repository(r) for r in repos]
    if branch in MAIN or git(places[0], "check-ref-format", "--branch", branch) != branch:
        raise StoreError("Give the change a branch of its own, not the main one.")
    if len(places) > 1 and not Settings().folder:
        raise StoreError("A change across several repositories needs an organization folder. Run onboarding first, or make one change for each.")
    change = Change.find(places[0], branch)
    if change:
        if change.value("closed") or set(change.places) != {name_of(p) for p in places}:
            raise StoreError("That branch was used for another change. Pick a new one.")
    else:
        home = home_for(places[0])
        if not Settings().folder:
            HOMES.insert(0, home)
        db = Database(home / "steno.db")
        number = phases.start(db, title, {name_of(p): branch for p in places})
        with db.writing() as link:
            link.executemany("UPDATE change_repositories SET path = ? WHERE change_id = ? AND repository = ?", [(str(p), number, name_of(p)) for p in places])
        change = Change.get(home, number)
    result = {"change": change.id, "phase": save(change, "Request", {"request": request}), "next": "Look into it, then call 'understand'."}
    waiting = [d for d in status()["open"] if d["needs_you"] != "nothing" and d["change"] != change.id]
    limit = next((int(v) for v in Settings().every("waiting-limit") if v.isdigit()), 3)
    if len(waiting) >= limit:
        result["already_waiting"] = {"tell_them_first": f"{len(waiting)} changes already wait for the person. Suggest settling one before starting this. If they'd rather go on, go on.",
                                     "changes": [f"{d['change']}. {d['title']}: {d['needs_you']}" for d in waiting]}
    return result


def understand(change, found, sources, not_seen, files, ticket=None):
    change = one(change)
    set_ticket(change, ticket) if ticket else None
    known, rating = first_rating(change, files)
    matches = related(change.db, named(change, files), change.id)
    save(change, "Understand", {"found": found, "sources": sources, "not_seen": not_seen, "related": matches})
    return {"same_files": matches, "known_about_the_files": known, "first_rating": rating, "next": "Settle anything open with the person, then call 'agree'."}


def set_ticket(change, key):
    found = change.db.rows("SELECT id, source FROM tickets WHERE key = ?", key.lstrip("#"))
    ours = [f for f in found if not f["source"].startswith("github:") or f["source"][7:] in change.places]
    if len(ours) != 1:
        raise StoreError(f"{len(ours)} tickets have the key '{key}'. " + ("Add it with 'remember', or use 'sync'." if not ours else "Leave it out."))
    change.set(ticket_id=ours[0]["id"])


def agree(change, goal, done_when, plan, files, edge_cases, tests, undo):
    change = one(change)
    _, rating = first_rating(change, files)
    files = [f"{name}: {path}" for name, paths in named(change, files).items() for path in paths]
    save(change, "Plan", {"goal": goal, "done_when": done_when, "plan": plan, "files": files, "edge_cases": edge_cases, "tests": tests,
                          "undo": undo, "rating": rating["rating"], "reasons": rating["reasons"]})
    change.set(needs_you="")
    branch = next(iter(change.places.values()))["branch"]
    return {"agreed": True, "first_rating": rating["rating"], "extra_testing": rating["extra_testing"], "next": f"Build it on '{branch}', commit, then call 'built'."}


def built(change, summary, extra_files=None):
    change = one(change)
    plan = change.proof("Plan")
    if not plan:
        raise StoreError(f"The change is still in {change.phase}.")
    extra_files, changed = {k.partition(": ")[2] or k: v for k, v in (extra_files or {}).items()}, change.files()
    if not any(changed.values()):
        raise StoreError("Nothing has been committed on its branch yet.")
    more = {f"{name}: {f['path']}": extra_files.get(f["path"], "") for name, files in changed.items() for f in files if f"{name}: {f['path']}" not in plan["files"]}
    if not all(len(why.split()) >= 3 for why in more.values()):
        raise StoreError(f"The plan didn't name these files. Say in extra_files why each was needed, or undo them: {', '.join(k for k, v in more.items() if len(v.split()) < 3)}")
    save(change, "Build", {"summary": summary, "extra_files": more or "none"})
    return {"checks": {name: {"run_from": p["path"], "needed": needed(change, name), "run_each_with":
                              f"bash {RUN} {shlex.quote(str(folder(change, name, 'tests')))} <step-name> -- <command>"} for name, p in change.places.items() if changed[name]},
            "next": "Run every check with a clean folder, then call 'tested'."}


def needed(change, name):
    """The checks this repository must have, from the organization's settings, and tries to break a dangerous change."""
    return (Settings().for_repo("required-checks", name) or ["all the project's own checks and tests"]) + \
        ["a step whose name starts with 'break': real attempts to make it fail"] * extra(change)


def extra(change):
    plan = change.proof("Plan") or {}
    return plan.get("rating") == "high" or any(r["rule"] == "past incident" for r in plan.get("reasons", []))


def tested(change, could_not_run=None):
    change, reasons = one(change), could_not_run or {}
    if not change.proof("Build"):
        raise StoreError(f"The change is still in {change.phase}. Call 'built' for the newest commit first.")
    checks, tips, touched, missing = [], change.tips(), {n: f for n, f in change.files().items() if f}, []
    for name in touched:
        place, before = folder(change, name, "tests"), change.base(name)
        ran, old = {}, {command: code for _, command, code in logs(place, before)}
        for step, command, code in logs(place, tips[name]):
            ran.setdefault(command, []).append((step, code))
        for command, runs in ran.items():
            codes = [code for _, code in runs]
            outcome, note = ("passed", "") if not any(codes) and None not in codes else \
                ("needs a look", ". It failed, then passed, so it isn't reliable") if codes[-1] == 0 else \
                ("needs a look", ". It fails without this change too") if old.get(command) else ("failed", "")
            checks.append({"name": f"{name}: {command}", "outcome": outcome, "proof": f"{place}/{runs[-1][0]}.log{note}"})
        wanted = Settings().for_repo("required-checks", name)
        left = [w for w in wanted if " ".join(shlex.split(w)) not in ran]
        if extra(change) and not any(s.startswith("break") for r in ran.values() for s, _ in r):
            left.append("break")
        if not ran and not left:
            left.append("tests")
        for check in left:
            if len(reasons.get(check, "").split()) < 3:
                missing.append(f"{name}: {check}")
            else:
                checks.append({"name": f"{name}: {check}", "outcome": "could not run", "proof": reasons[check]})
    if missing:
        raise StoreError(f"No saved run on the newest commit with a clean folder: {'; '.join(missing)}. Run each with run-check.sh, or say in could_not_run why it can't.")
    if not any(c["outcome"] != "could not run" for c in checks):
        raise StoreError("None of the project's checks ran. Get at least one to run, or ask the person how to go on.")
    checks += scan([f for files in touched.values() for f in files])
    ok = all(c["outcome"] != "failed" for c in checks)
    save(change, "Test", {"checks": checks}, "passed" if ok else "failed")
    return {"result": "passed" if ok else "failed", "checks": checks, "next": "Start the 'checker' agent." if ok else stuck(change) or "Fix it, commit, and call 'built' again."}


def stuck(change):
    if change.failures() < STUCK:
        return ""
    change.set(needs_you=f"{change.failures()} checks have failed. Decide how to go on")
    return "Stop. Tell the person what keeps failing, and ask with 'agree' how to go on."


# The review, by another agent. Without an agreed change it only gives advice, and nothing is saved.

def facts_of(change=None, repo=None, branch=None):
    if change:
        return [e for name, place in change.places.items() for e in facts.collect(change.db, name, place["path"], change.base(name), change.tips()[name], listed())]
    home = home_for(repo)
    db = Database(home / "steno.db") if (home / "steno.db").is_file() else Database(":memory:")
    return facts.collect(db, name_of(repo), repo, base_of(repo, branch), git(repo, "rev-parse", f"refs/heads/{branch}"), listed())


def start_review(repo, branch):
    repo = repository(repo)
    change = Change.find(repo, branch)
    if not base_of(repo, branch):
        raise StoreError(f"There is no branch '{branch}' in {repo.name} that started from the main one.")
    if not change:
        place = home_for(repo) / f"{re.sub(r'[^a-zA-Z0-9.-]+', '-', branch)}.evidence" / "review"
        place.mkdir(parents=True, exist_ok=True)
        return {"agreed": "Nobody agreed to this with Steno. Go by the request you were given. This review is advice, and isn't saved.",
                "base": base_of(repo, branch), "commit": git(repo, "rev-parse", f"refs/heads/{branch}"), "questions": questions(facts_of(None, repo, branch)), "save_proof_in": str(place)}
    if not change.proof("Test"):
        raise StoreError(f"The change is still in {change.phase}. It's reviewed once 'tested' has passed for the newest commit.")
    name = name_of(repo)
    place = folder(change, name, "review")
    place.mkdir(parents=True, exist_ok=True)
    return {"change": change.id, "title": change.title, "request": change.proof("Request")["request"], "agreed": {k: v for k, v in change.proof("Plan").items() if k != "reasons"},
            "tests": change.proof("Test")["checks"], "commits": {n: {"path": p["path"], "base": change.base(n), "commit": change.tips()[n]} for n, p in change.places.items()},
            "extra_testing": extra(change), "questions": questions(facts_of(change)), "save_proof_in": str(place)}


def finish_review(repo, branch, commit, result, untested, confidence, summary, answers=None, **topics):
    repo, answers = repository(repo), answers or {}
    change, tip = Change.find(repo, branch), git(repo, "rev-parse", f"refs/heads/{branch}")
    short = [t for t in TOPICS if len(topics.get(t, "").split()) < 3]
    if short:
        raise StoreError(f"Every review needs a short line, with a reason, on: {', '.join(short)}.")
    if commit != tip:
        raise StoreError(f"The branch is at {tip}, not {commit}. Review the newest commit.")
    if confidence.split()[0].strip(".,:").lower() not in ("high", "medium", "low"):
        raise StoreError("Start confidence with high, medium or low.")
    found = facts_of(change, repo, branch)
    if not change:
        return {"saved": False, "result": result, "rating": decide(found, answers) if result == "passed" else "not rated, it failed"}
    place = folder(change, name_of(repo), "review")
    ran = logs(place, tip)
    if result == "passed" and not any(code == 0 for _, _, code in ran):
        raise StoreError(f"No saved check in {place} passed on this commit with a clean folder. Run one with run-check.sh.")
    review = {**topics, "untested": untested, "confidence": confidence, "summary": summary, "proof": str(place), **({"answers": answers} if answers else {})}
    if result == "failed":
        save(change, "Review", review, "failed")
        return {"saved": True, "result": "failed", "next": stuck(change) or "It goes back to be fixed."}
    rating = decide(found, answers, floor=change.proof("Plan")["rating"])
    if rating["extra_testing"] and not any(s.startswith("break") for s, _, _ in ran) and not any(": break" in c["name"] or "/break" in c["proof"] for c in change.proof("Test")["checks"]):
        raise StoreError("This change needs extra testing, and nobody has tried to break it. Save real attempts as steps whose names start with 'break', then finish again.")
    save(change, "Review", review)
    save(change, "Classify", {"rating": rating["rating"], "reasons": rating["reasons"] or "No rule was set off.", "extra_testing": rating["extra_testing"], "could_merge_alone": rating["could_merge_alone"]})
    change.set(needs_you="")
    return {"saved": True, "result": "passed", "rating": shown(rating), "next": "The pull request can be opened."}


def shown(rating):
    """While the rules are being tried out, the person makes their own call before anyone shows them the rating."""
    return rating if Settings().every("show-rating") == ["yes"] else "Saved, and hidden until the person has made their own call with 'hand_over'."


def hand_over(change, decision, reason, call=None):
    change = one(change)
    if decision == "dropped":
        change.set(closed="dropped", needs_you="")
        return {"saved": True, "closed": "dropped"}
    stop = change.stop_pull_request()
    if stop:
        raise StoreError(f"It can't be handed over: {stop}")
    if not call:
        raise StoreError("Ask how closely they think it needed looking at: low, medium or high.")
    rating = change.proof("Classify")
    save(change, "Hand over", {"decision": decision, "reason": reason, "call": call, "rating": rating["rating"]}, "failed" if decision == "sent back" else "passed")
    change.set(closed="merged" if decision == "merged" else "", needs_you="")
    gap = RATINGS.index(rating["rating"]) - RATINGS.index(call)
    return {"saved": True, "steno_rated_it": rating, "compared": "the same" if not gap else "Steno was more careful" if gap > 0 else
            "Steno rated it too low, which is the serious mistake. Suggest one fix: to the area map first, or else a rule",
            "next": "Closed." if decision == "merged" else "Fix it, commit, and call 'built' again. If the plan changes, call 'agree' again."}


def ticket_of(change):
    row = change.db.rows("SELECT t.key, t.title, p.name FROM changes c JOIN tickets t ON t.id = c.ticket_id LEFT JOIN projects p ON p.id = t.project_id WHERE c.id = ?", change.id)
    return {"ticket": f"{row[0]['key']} {row[0]['title']}".strip(), "project": row[0]["name"] or "none"} if row else {}


def describe(change):
    now = change.phase
    asks = change.value("needs_you") or ("Merge it or send it back" if now == "Hand over" and change.value("pull_request") else "nothing")
    return {"change": change.id, "title": change.title, "phase": f"{phases.NAMES.index(now) + 1} of {len(phases.NAMES)}, {now}", "needs_you": asks,
            "where": {n: p["branch"] for n, p in change.places.items()}, **ticket_of(change)}


def status(change=None, needs_you=None):
    if change is None:
        return {"open": [describe(c) for home in homes() for c in Change.open(home)]}
    change = one(change)
    if needs_you is not None:
        change.set(needs_you=" ".join(needs_you.split()))
    return {**describe(change), "phases": dict(phases.overview(change.db, change.id, change.tips())), "plan": change.proof("Plan") or "not agreed yet"}


def guarded(call):
    """Turns every mistake the caller can fix into the same kind of error."""
    def run(**given):
        try:
            return call(**given)
        except (PhaseError, RuleError, facts.FactsError) as error:
            raise StoreError(str(error))
    return run


CALLS = {f.__name__: guarded(f) for f in (request, understand, agree, built, tested, start_review, finish_review, hand_over, status)}
