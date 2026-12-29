"""The four tools that move a change along. Claude Code asks the person before 'agree' runs, and only the
checker agent may use 'start_check' and 'finish_check' (see gate.py)."""
import datetime
import os
import re
from pathlib import Path

from change import ALWAYS, MAIN, PHASES, STUCK, Change, every, folder_for, git, top
from store import Store, StoreError, parse, sections, set_section

TEMPLATE = Path(__file__).with_name("change-record.md")
TEXT = {"type": "string"}
RISK = {"enum": ["simple", "risky"]}
LOOKS = ["nothing", "once-over", "review"]  # From least to most.
LOOK = {"enum": LOOKS, "description": "What the person does before merging"}
ASKS = {"nothing": "Merge it. Nothing in it needs a look", "once-over": "Look over the before and after, then merge it or send it back",
        "review": "Review it properly, then merge it or send it back"}
WHERE = {"repo": {**TEXT, "description": "Full path of the repository"}, "branch": TEXT}


def schema(properties, *required):
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


TOOLS = [
    {"name": "agree", "description": "Ask the person to agree to a change before building it. They see this and press yes. "
     "Needed before any edit, and again if the plan changes or turns out to be risky.",
     "inputSchema": schema({
         "title": TEXT, "request": {**TEXT, "description": "What they asked for, in their own words"},
         "goal": {**TEXT, "description": "What you think they want, in a sentence or two"},
         "done_when": {**TEXT, "description": "Results someone could observe"},
         "risk": RISK,
         "why": {**TEXT, "description": "Why it is simple or risky, in one or two lines"}, "person": LOOK,
         "plan": {**TEXT, "description": "One or two lines for a simple change. For a risky one: what it touches, what "
                  "depends on that, sources, what you couldn't see, what you're leaving alone, edge cases, and how each goal is proven"},
         "undo": {**TEXT, "description": "How to undo it, and what that can't fix"},
         "repos": {"type": "array", "items": TEXT, "minItems": 1, "description": "Full path of each repository it changes"},
         "branch": {**TEXT, "description": "Its own branch, the same name in each repository"},
         "record": {**TEXT, "description": "The id of its change record, if it already has one"}},
         "title", "request", "goal", "done_when", "risk", "why", "person", "plan", "undo", "repos", "branch")},
    {"name": "status", "description": "Where changes are. With no input, lists every open one: phase, what's done, what's left, "
     "and what needs the person. With a repo and branch, also set needs_you when you stop to ask, or done when it's merged or dropped.",
     "inputSchema": schema({**WHERE, "needs_you": TEXT, "done": {"type": "boolean"},
                           "decision": {**TEXT, "description": "What the person decided, in one line: merged as is, asked for a change, or found "
                                        "a problem; whether they looked; and if the rating was wrong, which way and why"}})},
    {"name": "start_check", "description": "Only for the checker agent. Starts a check, and gives what was agreed and where to save proof.",
     "inputSchema": schema({**WHERE, "record": TEXT}, "repo", "branch")},
    {"name": "finish_check", "description": "Only for the checker agent. Saves the result of a check.",
     "inputSchema": schema({
         **WHERE, "commit": {**TEXT, "description": "The full id of the commit you checked"},
         "result": {"enum": ["passed", "failed"]}, "risk": RISK, "person": LOOK,
         "kind": {**TEXT, "description": "The kind of change, in a few plain words, such as 'reworded label' or 'new page'"},
         "why": {**TEXT, "description": "Why the finished change is simple or risky"},
         "summary": {**TEXT, "description": "Markdown: each result that was promised and its proof, what you tried, "
                     "what you skipped and why, and problems found"},
         **{part: {**TEXT, "description": f"One line on {part}: what you considered, and why it does or doesn't apply"} for part in ALWAYS},
         "untested": {**TEXT, "description": "One line: what couldn't be tested, and how to check it. 'nothing' if everything was"},
         "confidence": {"enum": ["high", "medium", "low"], "description": "How sure you are that it will work, as checker.md defines it"},
         "confidence_why": {**TEXT, "description": "One or two lines: what that rests on, and what would raise it, such as something the person could look up"}},
         "repo", "branch", "commit", "result", "kind", "risk", "why", "person", "summary", *ALWAYS, "untested", "confidence", "confidence_why")},
]


def today():
    return str(datetime.date.today())


def repository(path):
    repo = top(path) if Path(path).is_absolute() else None
    if not repo:
        raise StoreError(f"'{path}' isn't the full path of a git repository.")
    return repo


def store():
    folder = os.environ.get("STENO_ORG_DIR")
    return Store(folder) if folder else None


# What a person reads

def most(looks):
    return max(looks, key=LOOKS.index)


def siblings(change):
    """The same change in its other repositories."""
    if not change.data.get("record"):
        return [change]
    return [c for c in every(change.file.parent) if c.data.get("record") == change.record and c.branch == change.branch] or [change]


def describe(change):
    """The status, in the same layout for every change."""
    parts = siblings(change)
    phase = min((c.phase for c in parts), key=PHASES.index)
    agreed, checked = change.agreed[-1] if change.agreed else None, [r for c in parts for r in c.rounds]
    done = [f"you agreed on {agreed['date']}" if agreed else "nobody has agreed to it yet"]
    if checked:
        done.append(f"checked {len(checked)} time{'s' * (len(checked) > 1)}, last one {checked[-1]['result']}")
    if any(c.pull_request for c in parts):
        done.append("pull request opened")
    left = {"Build": "building and checking, then the pull request", "Check": "checking, then the pull request",
            "Decide": "your decision" if any(c.pull_request for c in parts) else "the pull request, then your decision"}[phase]
    asks = [c.needs_you for c in parts if c.needs_you]
    if not asks and phase == "Decide" and any(c.pull_request for c in parts):
        asks = [ASKS[most(r["person"] for r in checked)]]
        asks += [f"Not tested: {' '.join(c.rounds[-1]['untested'].split())}" for c in parts if c.rounds and c.rounds[-1]["confidence"] == "low"]
    context = f"{agreed['goal']} {agreed['risk'].capitalize()}: {agreed['why']}" if agreed else "Only being checked."
    return "\n".join([
        f"- **Phase:** {PHASES.index(phase) + 2} of 4, {phase}",
        f"- **Done:** {'; '.join(done)}", f"- **Left:** {left}",
        f"- **Needs you:** {'; '.join(asks) or 'nothing'}", f"- **Context:** {' '.join(context.split())}",
        f"- **Where:** {', '.join(c.repo for c in parts)}, branch `{change.branch}`"])


def write_record(change, section=None, text=None):
    """Keep the record's status current, and add to one of its sections."""
    kept = store()
    if not kept or not change.data.get("record"):
        return
    with kept.lock():
        entry = kept.find(change.record)
        body = set_section(entry["body"], "Status", describe(change), False)
        if section:
            old = next((t for h, t in sections(body) if h and h.split(". ")[-1] == section), "")
            body = set_section(body, section, text, not old.startswith("_Not filled in yet"))
        entry["body"] = body
        kept.save(entry, "Steno")


def quiet(text):
    """Keep a '## ' line in someone's text from becoming a section of the record."""
    return re.sub(r"^## ", "### ", text.strip(), flags=re.M)


# The tools

def agree(title, request, goal, done_when, risk, why, person, plan, undo, repos, branch, record=None):
    places = [repository(r) for r in repos]
    if branch in MAIN or git(places[0], "check-ref-format", "--branch", branch) != branch:
        raise StoreError("Give the change a branch of its own, not the main one.")
    found = [Change.find(r, branch) or Change.new(r, branch, title) for r in places]
    if any(c.risk == "risky" for c in found) and risk != "risky":
        raise StoreError("This was already agreed as risky, and risk only goes up.")
    if any(c.done or c.pull_request and c.title != title for c in found):
        raise StoreError("That branch was used for another change. Pick a new one.")
    deal = {"date": today(), "request": request, "goal": goal, "done_when": done_when, "risk": risk, "why": why, "person": person,
            "plan": plan, "undo": undo}
    record = record or next((c.data["record"] for c in found if c.data.get("record")), None)
    first = not any(c.agreed for c in found)
    kept = store()
    if kept and not record:
        _, body = parse(TEMPLATE.read_text(encoding="utf-8"))
        record = kept.record(body, title=title, pillar="history", kind="change", source="asked in chat", by="Steno")["id"]
    for change, repo in zip(found, places):
        change.data.update(title=title, path=str(repo), record=record, failed=0, needs_you="")
        if change.phase == "Decide" and not change.pull_request and change.stop_pull_request():
            change.data["phase"] = "Build"
        change.agreed.append(deal)
        change.save()
    write_record(found[0], "Request", f"- **Asked:** {quiet(request)}\n- **Agreed:** yes, {today()}\n- **Goal:** {quiet(goal)}\n"
                 f"- **Done when:** {quiet(done_when)}")
    write_record(found[0], "Plan", ("" if first else f"### Changed {today()}\n\n") +
                 f"- **Risk:** {risk}. {quiet(why)}\n- **You do:** {person}\n- **Undo:** {quiet(undo)}\n\n{quiet(plan)}")
    return {"agreed": True, "branch": branch, "record": record, "next": f"Build it on '{branch}'."}


def one(repo, branch):
    place = repository(repo)
    change = Change.find(place, branch)
    if not change:
        raise StoreError(f"There is no change on '{branch}' in {place.name}.")
    return change


def alone(change):
    """Whether it could have merged without a person. Only noted, so the rules can be judged later: nothing merges alone."""
    if not change.rounds:
        return "no, it wasn't checked"
    last = change.rounds[-1]
    for wrong, reason in ((last["result"] != "passed", "its last check failed"), (last["commit"] != change.tip() and change.tip(), "it changed after its last check"),
                          ("risky" in (last["risk"], change.risk), "it's risky"), (last["person"] != "nothing", f"it needed a {last['person']}"),
                          (last["confidence"] == "low", "something that matters wasn't tested")):
        if wrong:
            return f"no, {reason}"
    return "yes, simple, passed, and nothing for a person to look at"


def status(repo=None, branch=None, needs_you=None, done=None, decision=None):
    if bool(repo) != bool(branch):
        raise StoreError("Give both the repo and the branch, or neither.")
    if repo:
        change = one(repo, branch)
        if needs_you is not None:
            change.data["needs_you"] = " ".join(needs_you.split())
        if done is not None:
            change.data["done"] = done
        change.save()
        write_record(change)
        if decision:
            write_record(change, "Decision", f"- **Decided {today()}:** {quiet(decision)}\n- **Could have merged alone:** {alone(change)}\n"
                         f"- **Outcome {today()}:** unknown")
        return {"title": change.title, "status": describe(change), "record": change.data.get("record")}
    kept = store()
    here = top(os.getcwd())
    folder = kept.root / "gates" if kept else here and folder_for(here)
    seen, out = set(), []
    for change in every(folder) if folder else []:
        key = (change.data.get("record") or change.file, change.branch)
        if not change.done and key not in seen:
            seen.add(key)
            out.append({"title": change.title, "status": describe(change), "record": change.data.get("record")})
    return {"open": out}


def evidence(change):
    """Proof goes beside the record, in a folder for each check."""
    kept = store()
    home = change.file.with_suffix(".evidence")
    if kept and change.data.get("record"):
        home = kept.find(change.record)["path"].with_suffix(".evidence")
    return home / re.sub(r"[^\w.-]+", "-", change.repo) / f"round-{len(change.rounds) + 1}"


def start_check(repo, branch, record=None):
    place = repository(repo)
    change = Change.find(place, branch) or Change.new(place, branch, git(place, "log", "-1", "--format=%s", branch) or branch)
    if not change.tip():
        raise StoreError(f"There is no branch '{branch}' in {place.name}.")
    if record and not change.data.get("record"):
        store() and store().find(record)
        change.data["record"] = record
    change.data.update(phase="Check", path=str(place))
    change.save()
    write_record(change)
    folder = evidence(change)
    folder.mkdir(parents=True, exist_ok=True)
    return {"title": change.title, "agreed": change.agreed[-1] if change.agreed else "Nobody agreed to a plan with Steno. "
            "Use the record, or the request you were given.", "record": change.data.get("record"),
            "base": change.base(), "commit": change.tip(), "risky_files": change.risky_files(),
            "earlier_rounds": change.rounds, "save_proof_in": str(folder)}


def proof(folder, commit):
    """Whether run-check.sh saved a passing check of exactly this commit here."""
    for log in Path(folder).glob("*.log"):
        text = log.read_text(encoding="utf-8", errors="replace")
        if re.search(rf"^commit:  {commit}$", text, re.M) and re.search(r"^exit code: 0\s*\Z", text, re.M):
            return True
    return False


def finish_check(repo, branch, commit, result, kind, risk, why, person, summary, untested, confidence, confidence_why, **lines):
    empty = [part for part in ALWAYS if len(lines.get(part, "").split()) < 3]
    if empty or not untested.strip():
        raise StoreError(f"Every check needs a short line, with a reason, on: {', '.join(empty or ['untested'])}.")
    change = one(repo, branch)
    if change.phase != "Check":
        raise StoreError("Use start_check first.")
    if commit != change.tip():
        raise StoreError(f"The branch is at {change.tip()}, not {commit}. Check the newest commit.")
    folder = evidence(change)
    if result == "passed" and not proof(folder, commit):
        raise StoreError(f"No saved check in {folder} passed on this commit with a clean folder. Run one with run-check.sh.")
    if change.risk == "risky" or change.risky_files():
        risk = "risky"
    person = most([person, "once-over" if confidence == "low" else "nothing", *(a["person"] for a in change.agreed[-1:])])
    number = len(change.rounds) + 1
    change.rounds.append({"date": today(), "commit": commit, "result": result, "kind": kind, "risk": risk, "why": why, "person": person, "summary": summary,
                          "untested": untested, "confidence": confidence, "confidence_why": confidence_why, **{part: lines[part] for part in ALWAYS}, "evidence": str(folder)})
    passed = result == "passed"
    change.data.update(phase="Decide" if passed else "Build", failed=0 if passed else change.failed + 1, needs_you="")
    problem = change.stop_pull_request() if passed and change.agreed else ""
    if change.failed >= STUCK:
        change.data["needs_you"] = f"{change.failed} checks in a row failed. Decide how to go on"
    elif problem:
        change.data["needs_you"] = "It turned out to be risky. Agree to that, or change the plan"
    change.save()
    write_record(change, "Checks", f"### Check {number} of {change.repo}: {result}\n\n- **Kind:** {quiet(kind)}\n- **Commit:** `{commit}`\n- **Risk:** {risk}. {quiet(why)}\n- **You do:** {person}\n"
                 + "".join(f"- **{part.capitalize()}:** {quiet(lines[part])}\n" for part in ALWAYS) +
                 f"- **Couldn't be tested:** {quiet(untested)}\n- **Confidence:** {confidence}. {quiet(confidence_why)}\n- **Proof:** `{folder}`\n\n{quiet(summary)}")
    return {"saved": True, "result": result, "risk": risk, "next": problem or change.needs_you or
            ("The pull request can be opened. Its note starts with what wasn't tested." if passed and confidence == "low" else
             "The pull request can be opened." if passed else "It goes back to be fixed.")}


CALLS = {"agree": agree, "status": status, "start_check": start_check, "finish_check": finish_check}
