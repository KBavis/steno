#!/usr/bin/env python3
"""Runs the onboarding flow in questions.json.

Picks the next question, checks and saves answers and findings, and rewrites
the onboarding part of settings.md. Needs only Python 3.

  flow.py next                      the next question or step, or done
  flow.py show ID                   one question, with its current answer
  flow.py answer ID [CHOICE ...] [--text TEXT] --by NAME
  flow.py found FILE [--draft]      save systems and findings from a JSON file, or
                                    with --draft, only check the file
  flow.py allow-merge SYSTEM yes|no --by NAME
                                    whether agents may merge there. Off unless a person says yes
  flow.py drop-system ID            remove a system and its findings
  flow.py redo ID_OR_SECTION [--system ID]
                                    clear one part so it's done again
  flow.py view                      the whole setup in plain words, changing nothing
  flow.py status                    what's set, open, and missing
  flow.py page                      open the setup page in the person's browser, and keep it running
  flow.py suggest ID [CHOICE ...] --text TEXT
                                    show your draft for a question on the page
  flow.py wait                      with the page open: wait until there's something for you to do
  flow.py check                     check questions.json itself

Every question also accepts the choices "other" (with --text) and "unknown".
A finding is something the agent works out from the sources. The person checks
it at the question in its shown_in. A finding with per=system is kept for each
system, as ID@SYSTEM. One with exact=true is a list that the permissions hook
reads, so it's written as it is, and "found" can add to it but not shorten it.
"""
import argparse
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "tools"))
START, END = "<!-- steno onboarding: start -->", "<!-- steno onboarding: end -->"
KINDS = {"one", "many", "draft", "step", "find"}


class FlowError(Exception):
    pass


def load_flow(path=HERE / "questions.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def by_id(items):
    return {item["id"]: item for item in items}


def ordered(flow, when="start"):
    return [q for s in flow["sections"] if s["when"] == when
            for q in flow["questions"] if q["section"] == s["id"]]


def key(item, system):
    return f"{item['id']}@{system}" if system else item["id"]


def owners(finding, state):
    return list(state["systems"]) if finding.get("per") == "system" else [None]


def missing(flow, state):
    """What the agent still has to find, and for which systems."""
    left = []
    for f in flow["findings"]:
        who = [s for s in owners(f, state) if key(f, s) not in state["findings"]]
        if who or not state["systems"]:
            left.append((f, [s for s in who if s]))
    return left


def picked(item, choices):
    """The options an answer stands for, with "unknown" read as its safe choice."""
    values = [item.get("unknown", c) if c == "unknown" else c for c in choices]
    return [o for o in item.get("options", []) if o["value"] in values]


def stopped(flow, answers):
    for q in flow["questions"]:
        choices = answers.get(q["id"], {}).get("choices", [])
        if q.get("unknown") == "stop" and {"unknown", "other"} & set(choices):
            return q
        if any(o.get("stop") for o in picked(q, choices)):
            return q
    return None


def next_question(flow, state):
    if stopped(flow, state["answers"]):
        return None
    return next((q for q in ordered(flow) if (missing(flow, state) if q["kind"] == "find"
                                              else q["id"] not in state["answers"])), None)


def no_login(text, where):
    if re.search(r"https?://[^/\s]+@", text):
        raise FlowError(f"{where}: that link has a login in it. Use the plain link")


def check_answer(question, choices, text):
    qid, kind = question["id"], question["kind"]
    no_login(text, qid)
    if len(set(choices)) != len(choices):
        raise FlowError(f"{qid}: the same choice was given twice")
    if kind == "find":
        raise FlowError(f"{qid}: this one isn't answered. Save what you found with: flow.py found FILE")
    if kind in ("draft", "step"):
        if set(choices) - {"unknown"}:
            raise FlowError(f"{qid}: this one isn't multiple choice. Use --text, or unknown")
        if not choices and not text:
            raise FlowError(f"{qid}: say what was confirmed with --text, or answer unknown")
        return
    known = by_value(question)
    bad = [c for c in choices if c not in known and c not in ("other", "unknown")]
    if bad:
        raise FlowError(f"{qid}: not a choice: {', '.join(bad)}. Use {', '.join(known)}, other or unknown")
    if not choices:
        raise FlowError(f"{qid}: pick a choice")
    if len(choices) > 1 and (kind == "one" or "unknown" in choices
                             or set(choices) & set(question.get("exclusive", []))):
        raise FlowError(f"{qid}: those choices can't be picked together")
    if not text:
        for c in choices:
            needed = "What it is" if c == "other" else known.get(c, {}).get("needs_text")
            if needed:
                raise FlowError(f"{qid}: '{c}' needs --text: {needed}")


def by_value(item):
    return {o["value"]: o for o in item.get("options", [])}


def outcome(flow, state):
    """Work out every setting and gap. Settings are kept per system, with None for the organization."""
    settings, gaps = {None: {}} | {s: {} for s in state["systems"]}, []
    for q in flow["questions"]:
        answer = state["answers"].get(q["id"])
        values = list(q.get("always", []))  # fixed limits hold even before the question is answered
        if answer:
            text, choices = answer["text"], answer["choices"]
            options = picked(q, choices)
            found = [o["gap"] for o in options if o.get("gap")]
            if "unknown" in choices:
                found.append(f"Nobody knew: {q['ask']}")
            if "other" in choices and q.get("other") != "setting":
                found.append(f"Not supported yet: {text}")
            gaps += [{"id": q["id"], "gap": g} for g in found]
            values += [o["set"] for o in options if o.get("set")] + ([text] if text else [])
        if q.get("setting") and (answer or values):
            settings[None][q["setting"]] = "; ".join(values) or "unknown"
    for f in flow["findings"]:
        for system in owners(f, state):
            found, values = state["findings"].get(key(f, system)), list(f.get("always", []))
            if not found:
                if values:
                    settings[system][f["id"]] = "; ".join(values)
                continue
            seen = "" if f["shown_in"] in state["answers"] else ". Not confirmed yet"
            text, note = found.get("text", ""), ""
            if found.get("source"):
                note = f" (from {short(found['source'])}{seen})"
            if found.get("unknown") and not f.get("exact"):
                # Say plainly that it isn't known, so the careful choice never reads like a fact.
                if values and not text:  # a fixed list with nothing to add
                    note = ""
                else:
                    values.append("unknown")
                    values += [f"until someone knows, {f['careful']}"] if f.get("careful") else []
                    values += [f"found so far: {text}"] if text else []
            else:
                values += [by_value(f)[found["choice"]]["set"]] if found.get("choice") else []
                values += [text] if text else []
            if found.get("unknown") and not f.get("no_gap"):
                gaps.append({"id": f["id"], "gap": f"Couldn't find: {f['what']}. Looked in: {found['unknown']}"}
                            | ({"system": system} if system else {}))
            if f.get("exact"):  # a hook reads this line, so write only the list itself
                if values:
                    settings[system][f["id"]] = "; ".join(values)
                continue
            settings[system][f["id"]] = ("; ".join(values) or "unknown") + note
    for system in state["systems"]:
        settings[system]["agents-may-merge"] = "yes" if may_merge(state, system) else "no"
    return settings, gaps


def releases_by_person(state, system):
    return state["findings"].get(f"merging-and-releasing@{system}", {}).get("choice") == "person"


def may_merge(state, system):
    return system in state.get("may_merge", {}) and releases_by_person(state, system)


def names_in(text):
    return [one_line(part) for part in text.split(";") if one_line(part)]


def short(source):
    """Shorten links to one version of a file. onboarding.json keeps the full link."""
    return re.sub(r"https://[^/\s]+/[^/\s]+/([^/\s]+)/(?:blob|tree|src)/([0-9a-f]{7})[0-9a-f]*/([^\s,;)]+)", r"\1/\3@\2", source)


def org_dir():
    raw = os.environ.get("STENO_ORG_DIR")
    if not raw:
        raise FlowError("Set STENO_ORG_DIR to the organization's private folder first")
    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        raise FlowError(f"{path} isn't a folder. Create it first")
    for parent in HERE.parents:
        if (parent / ".git").exists() and (path == parent or parent in path.parents):
            raise FlowError("The organization folder must be outside the Steno repository")
    return path


def one_line(text):
    return " ".join(text.replace("<!--", "").replace("-->", "").split())


def write(path, text):
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)


def load_state(folder, flow):
    path = folder / "onboarding.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if "findings" in data:
        return data
    return from_older(flow, data)


def from_older(flow, data):
    """Older versions asked for more. Keep what still fits, and the rest as hints in 'earlier'."""
    answers = dict(data.get("answers", data))
    state = {"systems": data.get("systems", {}), "answers": answers, "findings": {}, "earlier": {}}
    personal = answers.get("personal-data", {}).get("choices")
    if "off-limits" in answers and personal != ["no"]:
        if personal in (["yes"], ["unknown"]):
            kept = [c for c in answers["off-limits"]["choices"] if c == "other"]
            answers["off-limits"] = answers["off-limits"] | {"choices": ["check-first", *kept]}
        else:
            state["earlier"]["off-limits"] = answers.pop("off-limits")
    if "code" in answers and "repos" in answers and not answers["code"]["text"]:
        answers["code"] = answers["code"] | {"text": answers["repos"]["text"]}
    questions = by_id(flow["questions"])
    for qid in list(answers):
        try:
            check_answer(questions[qid], answers[qid]["choices"], answers[qid]["text"])
        except (KeyError, FlowError):
            state["earlier"][qid] = answers.pop(qid)
    return state


def save(folder, flow, state):
    path = folder / "settings.md"
    old = path.read_text(encoding="utf-8") if path.exists() else "# Settings\n"
    state["may_merge"] = {s: v for s, v in state.get("may_merge", {}).items() if may_merge(state, s)}
    settings, _ = outcome(flow, state)
    lines = [START, "<!-- Written by onboarding. Change an answer there, not here. -->", ""]
    lines += [f"- **{name}:** {one_line(value)}" for name, value in settings[None].items()]
    for system, info in state["systems"].items():
        lines += ["", f"## System: {one_line(info['name'])}", "", f"- **repos:** {one_line(', '.join(info['repos']))}"]
        lines += [f"- **{name}:** {one_line(value)}" for name, value in settings[system].items()]
    block = "\n".join(lines + ["", END])
    if START in old and END in old:
        new = old[:old.index(START)] + block + old[old.index(END) + len(END):]
    else:
        new = old.rstrip() + "\n\n" + block + "\n"
    write(folder / "onboarding.json", json.dumps(state, indent=2, ensure_ascii=False) + "\n")
    write(path, new)


def reopen(state, qid):
    """What this question showed has changed, so the person has to check it again."""
    state.get("suggestions", {}).pop(qid, None)  # Drafted before this changed.
    if qid in state["answers"]:
        state["earlier"][qid] = state["answers"].pop(qid)


def save_found(flow, state, data):
    """Check everything in the file before changing anything."""
    today, known = datetime.date.today().isoformat(), by_id(flow["findings"])
    if not isinstance(data, dict) or set(data) - {"systems", "findings"}:
        raise FlowError('The file needs {"systems": {...}, "findings": [...]}')
    systems, new = dict(state["systems"]), {}
    for name, info in data.get("systems", {}).items():
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
            raise FlowError(f"{name}: give the system a short id, in lower case with dashes, such as online-shop")
        if not info.get("name") or not info.get("repos") or not isinstance(info["repos"], list):
            raise FlowError(f"{name}: a system needs a name and a list of repos")
        no_login(" ".join(info["repos"]), name)
        lines = info.get("connections", [c for c in systems.get(name, {}).get("connections", []) if c["from"] in info["repos"]])
        if not isinstance(lines, list) or not all(isinstance(c, dict) and set(c) == {"from", "to", "what"} and all(isinstance(v, str) and v.strip() for v in c.values()) and c["from"] in info["repos"] for c in lines):
            raise FlowError(f'{name}: each connection is {{"from": one of its repos, "to": a repo or an outside service, "what": a few words}}')
        no_login(" ".join(v for c in lines for v in c.values()), name)
        systems[name] = {"name": info["name"], "repos": info["repos"], "on": today} | ({"connections": lines} if lines else {})
    if not systems:
        raise FlowError("Name at least one system")
    for item in data.get("findings", []):
        fid, system = item.get("id"), item.get("system")
        if fid not in known:
            raise FlowError(f"Nothing to find is called {fid}. Use {', '.join(known)}")
        f, where = known[fid], f"{fid} for {system}" if system else fid
        if (f.get("per") == "system") != bool(system) or system and system not in systems:
            raise FlowError(f"{where}: " + (f"name a system: {', '.join(systems)}" if f.get("per") == "system"
                                            else "this is for the whole organization, so leave out the system"))
        entry = {k: str(item[k]).strip() for k in ("text", "choice", "source", "unknown") if item.get(k)}
        no_login(" ".join(entry.values()), where)
        if entry.get("unknown"):
            if entry.get("choice"):
                raise FlowError(f"{where}: a choice means it's known. Put what you did find in text, with its source")
            if entry.get("text") and not entry.get("source"):
                raise FlowError(f'{where}: say where the text came from with "source"')
        elif not entry.get("source"):
            raise FlowError(f'{where}: say where this came from with "source", or use "unknown" to say where you looked')
        elif f.get("options"):
            if entry.get("choice") not in by_value(f):
                raise FlowError(f"{where}: needs a choice: {', '.join(by_value(f))}")
        elif not entry.get("text") or entry.get("choice"):
            raise FlowError(f'{where}: say what you found with "text"')
        if f.get("exact"):
            names = names_in(entry.get("text", ""))
            if {n.lower() for n in names} & {"none", "unknown", "n/a"}:
                raise FlowError(f'{where}: list only real names. If there are none, use "unknown" to say where you looked')
            gone = set(names_in(state["findings"].get(key(f, system), {}).get("text", ""))) - set(names)
            if gone:
                raise FlowError(f"{where}: this would unblock {', '.join(sorted(gone))}. Keep them, or if the person agrees, "
                                f"run redo {fid} first")
            if names:
                entry["text"] = "; ".join(names)
        new[key(f, system)] = entry | {"on": today}
        reopen(state, f["shown_in"])
    if data.get("systems"):
        reopen(state, "picture")
    state["systems"] = systems
    state["findings"].update(new)
    return list(new)


def turn(flow, state):
    """Whose turn it is while the page is open: 'claude', 'person', or 'done'."""
    question = next_question(flow, state)
    if not question:
        return "done"
    drafted = question["section"] in ("review", "finish")  # The person checks something here, so there has to be something.
    mine = question["kind"] in ("find", "step") or question["id"] in state.get("notes", {}) or drafted and question["id"] not in state.get("suggestions", {})
    return "claude" if mine else "person"


def wait(folder, flow, seconds=540):
    """Give Claude its next job from the page, or say that nothing happened yet."""
    end = time.monotonic() + seconds
    while True:
        with lock(folder):
            state = load_state(folder, flow)
            jobs, notes, whose = state.pop("jobs", []), state.get("notes", {}), turn(flow, state)
            if jobs:
                save(folder, flow, state)
        if jobs or whose != "person":
            return {"do_now": jobs, "corrections": notes, "turn": whose, "next": describe(next_question(flow, state), flow, state)}
        if time.monotonic() > end:
            return {"turn": "person", "nothing_yet": "Run wait again if the person is still going, or end your turn."}
        time.sleep(1)


def lock(folder):
    """One writer at a time: the page and Claude both save here."""
    from store import Store
    return Store(folder).lock()


def describe(question, flow, state):
    answers = state["answers"]
    if question is None:
        stop = stopped(flow, answers)
        if stop:
            return {"stopped": stop["id"], "why": "Claude may not read this organization's information yet. Connect nothing."}
        return {"done": True, "ask_later": [{"id": q["id"], "when": q.get("when", ""), "ask": q["ask"]}
                                            for q in ordered(flow, "later") if q["id"] not in answers]}
    shown = dict(question)
    if question["kind"] == "find":
        hidden = ("shown_in", "per", "always", "no_gap")
        shown["systems"] = state["systems"]
        shown["to_find"] = [{k: v for k, v in f.items() if k not in hidden}
                            | ({"for_systems": who or "each system you find"} if f.get("per") else {})
                            for f, who in missing(flow, state)]
        if state["earlier"]:
            shown["earlier_answers"] = state["earlier"]
        return shown
    if question["id"] in answers:
        shown["current_answer"] = answers[question["id"]]
    elif question["id"] in state["earlier"]:
        shown["earlier_answer"] = state["earlier"][question["id"]]
    ids = {f["id"] for f in flow["findings"] if f["shown_in"] == question["id"]}
    if ids:
        settings, _ = outcome(flow, state)
        shown["findings"] = {name: value for name, value in settings[None].items() if name in ids}
        if question["id"] == "picture":
            shown["systems"] = {s: info | {"findings": settings[s]} for s, info in state["systems"].items()}
    return shown


def view(folder, flow, state):
    """The whole setup as a page to read. It changes nothing."""
    from store import PILLARS, Store

    settings, _ = outcome(flow, state)
    asked = {q["setting"] for q in flow["questions"] if q.get("setting")}

    def lines(values):
        return [f"- **{name.replace('-', ' ').capitalize()}:** {one_line(value)}" for name, value in values.items()]

    page = ["# Your setup", "", "## What you told me", ""]
    page += lines({k: v for k, v in settings[None].items() if k in asked}) or ["Nothing yet."]
    page += ["", "## What I worked out", ""]
    page += lines({k: v for k, v in settings[None].items() if k not in asked}) or ["Nothing yet."]
    for system, info in state["systems"].items():
        page += ["", f"## System: {one_line(info['name'])}", "", f"- **Repos:** {', '.join(info['repos'])}"]
        page += lines(settings[system])

    entries = [e["header"] for e in Store(folder).entries()]
    confirmed = sum(e["status"] == "confirmed" for e in entries)
    page += ["", "## What agents know", "",
             f"{len(entries)} entries: {confirmed} confirmed by a person, {len(entries) - confirmed} still a guess."]
    for pillar in PILLARS:
        mine = [e for e in entries if e["pillar"] == pillar]
        if mine:
            page += ["", f"**{pillar.capitalize()}**", ""]
            page += [f"- {e['title']} ({e['status']}, `{e['id']}`)" for e in mine]

    gaps = folder / "gaps.md"
    still = re.findall(r"^- \[ \] (G\d+: .*)$", gaps.read_text(encoding="utf-8"), re.M) if gaps.exists() else []
    page += ["", "## What's still missing", ""] + ([f"- {g}" for g in still] or ["No open gaps."])
    left = [q for q in ordered(flow) if (missing(flow, state) if q["kind"] == "find" else q["id"] not in state["answers"])]
    if left:
        page += ["", "## Setup steps left", ""] + [f"- **{q['id'].replace('-', ' ').capitalize()}:** decides {q['decides'][0].lower()}{q['decides'][1:]}" for q in left]
    return "\n".join(page)


def check_flow(flow):
    problems, sections = [], {s["id"] for s in flow["sections"]}
    order = [q["id"] for q in ordered(flow) + ordered(flow, "later")]
    items = flow["questions"] + flow["findings"]
    if len(by_id(items)) != len(items):
        problems.append("two items share an id")
    names = [q["setting"] for q in flow["questions"] if q.get("setting")] + [f["id"] for f in flow["findings"]]
    problems += [f"setting {n} is used twice" for n in sorted(set(names)) if names.count(n) > 1]
    finds = [q["id"] for q in flow["questions"] if q["kind"] == "find"]
    if len(finds) != 1:
        problems.append("there must be exactly one step of kind find")
    for q in flow["questions"]:
        qid, values = q["id"], list(by_value(q))
        if q["section"] not in sections:
            problems.append(f"{qid}: unknown section {q['section']}")
        if q["kind"] not in KINDS:
            problems.append(f"{qid}: unknown kind {q['kind']}")
        if q["kind"] in ("one", "many") and not values:
            problems.append(f"{qid}: has no options")
        if q.get("unknown") not in (None, "stop", *values):
            problems.append(f"{qid}: unknown points at a missing option")
        if qid in sections and qid not in finds:
            problems.append(f"{qid}: a question and a section share an id")
    for f in flow["findings"]:
        if f["shown_in"] not in order or finds and order.index(f["shown_in"]) < order.index(finds[0]):
            problems.append(f"{f['id']}: must be shown at a question after the look step")
        if f.get("exact") and f.get("options"):
            problems.append(f"{f['id']}: an exact list can't have options")
        if f.get("options") and not f.get("careful"):
            problems.append(f"{f['id']}: say what to do until it's known, with careful")
    return problems


def run(argv, page=False):
    """One command. From the page, what Claude has to do next is kept for 'wait'."""
    if argv[:1] == ["wait"]:
        return wait(org_dir(), load_flow())
    if argv[:1] == ["page"]:
        import page as setup
        return setup.serve(org_dir())
    if argv[:1] and argv[0] in ("next", "show", "view", "status", "check") or {"-h", "--help"} & set(argv):
        return command(argv)
    folder = org_dir()
    with lock(folder):
        result = command(argv)
        jobs = {k: result[k] for k in ("do_now", "add_gaps") if page and result.get(k)}
        if jobs:
            flow = load_flow()
            state = load_state(folder, flow)
            state.setdefault("jobs", []).append({"after": result["saved"], **jobs})
            save(folder, flow, state)
        return result


def command(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["next", "show", "answer", "found", "allow-merge", "drop-system", "redo", "view", "status", "check", "suggest", "correct", "page", "wait"])
    parser.add_argument("id", nargs="?")
    parser.add_argument("choices", nargs="*")
    for option in ("--text", "--by", "--system"):
        parser.add_argument(option, default="")
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(argv)
    flow = load_flow()
    if args.command == "check":
        problems = check_flow(flow)
        if problems:
            raise FlowError("\n".join(problems))
        return {"ok": True, "questions": len(flow["questions"]), "findings": len(flow["findings"])}

    folder = org_dir()
    state, questions = load_state(folder, flow), by_id(flow["questions"])
    answers, stop = state["answers"], stopped(flow, state["answers"])

    def finish(**result):
        save(folder, flow, state)
        return result | {"next": describe(next_question(flow, state), flow, state)}

    if args.command == "next":
        return describe(next_question(flow, state), flow, state)
    if args.command == "view":
        return view(folder, flow, state)
    if args.command == "status":
        settings, _ = outcome(flow, state)
        return {"settings": settings.pop(None), "systems": {
                    s: info | {"settings": settings[s]} for s, info in state["systems"].items()},
                "still_to_find": [f["id"] for f, _ in missing(flow, state)],
                "still_to_ask": [q["id"] for q in ordered(flow) if q["kind"] != "find" and q["id"] not in answers],
                "next": describe(next_question(flow, state), flow, state)}
    if args.command in ("show", "answer", "suggest", "correct") and args.id not in questions:
        raise FlowError(f"No question called {args.id}")
    if args.command == "show":
        return describe(questions[args.id], flow, state)
    if args.command == "suggest":
        if not args.text.strip():
            raise FlowError("Give your draft with --text, and where it came from")
        bad = set(args.choices) - set(by_value(questions[args.id]))
        if bad:
            raise FlowError(f"{args.id}: not a choice: {', '.join(sorted(bad))}")
        state.setdefault("suggestions", {})[args.id] = {"text": args.text.strip(), "choices": args.choices}
        state.get("notes", {}).pop(args.id, None)
        return finish(suggested=args.id)
    if args.command == "correct":  # From the page: the person says what's wrong with a draft.
        if not args.text.strip():
            raise FlowError("Say what's wrong or missing")
        no_login(args.text, args.id)
        state.setdefault("notes", {})[args.id] = args.text.strip()
        return finish(noted=args.id)
    if args.command == "answer":
        question = questions[args.id]
        if stop and stop["id"] != args.id:
            raise FlowError(f"Setup is stopped at {stop['id']}. Answer that first")
        if not args.by.strip():
            raise FlowError("Say who answered with --by")
        if args.id in {f["shown_in"] for f in flow["findings"]} and missing(flow, state):
            raise FlowError(f"{args.id}: finish the look step first, so the person has something to check")
        check_answer(question, args.choices, args.text.strip())
        if args.id in answers:  # An old change is judged by the answers of its time.
            state.setdefault("history", []).append({"id": args.id, **answers[args.id], "until": datetime.date.today().isoformat()})
        answers[args.id] = {"choices": args.choices, "text": args.text.strip(),
                            "by": args.by.strip(), "on": datetime.date.today().isoformat()}
        for kept in ("earlier", "suggestions", "notes"):
            state.get(kept, {}).pop(args.id, None)
        return finish(saved=args.id, do_now=[o["then"] for o in picked(question, args.choices) if o.get("then")],
                      add_gaps=[g for g in outcome(flow, state)[1] if g["id"] == args.id])
    if args.command == "found":
        unanswered = [q["id"] for q in ordered(flow)[:[q["kind"] for q in ordered(flow)].index("find")]
                      if q["id"] not in answers]
        if stop or unanswered and not args.draft:
            raise FlowError(f"Answer {stop['id'] if stop else unanswered[0]} first. Nothing may be read before that")
        if not args.id or not Path(args.id).is_file():
            raise FlowError("Give the path of a JSON file with what you found")
        saved = save_found(flow, state, json.loads(Path(args.id).read_text(encoding="utf-8-sig")))
        if args.draft:
            return {"fits": saved, "saved": "nothing"}
        return finish(saved=saved, add_gaps=[g for g in outcome(flow, state)[1]
                                             if key(g, g.get("system")) in saved])
    if args.command == "allow-merge":
        if args.id not in state["systems"] or args.choices not in (["yes"], ["no"]):
            raise FlowError(f"Say which system, and yes or no. There is {', '.join(state['systems'])}")
        if not args.by.strip():
            raise FlowError("Say who decided with --by")
        state.setdefault("may_merge", {}).pop(args.id, None)
        if args.choices == ["yes"]:
            if not releases_by_person(state, args.id) or "picture" not in answers:
                raise FlowError(f"{args.id}: only possible once a person has confirmed that merging doesn't release")
            state["may_merge"][args.id] = {"by": args.by.strip(), "on": datetime.date.today().isoformat()}
        return finish(system=args.id, agents_may_merge=args.choices[0])
    if args.command == "drop-system":
        if args.id not in state["systems"]:
            raise FlowError(f"No system called {args.id}")
        gone = {args.id: state["systems"].pop(args.id)}
        gone |= {k: state["findings"].pop(k) for k in list(state["findings"]) if k.endswith("@" + args.id)}
        return finish(removed=gone)
    # redo
    if args.system and args.system not in state["systems"]:
        raise FlowError(f"No system called {args.system}")
    finding_ids = by_id(flow["findings"])
    chosen = [q["id"] for q in flow["questions"] if args.id in (q["id"], q["section"])]
    again = list(finding_ids) if "look" in chosen else [args.id] if args.id in finding_ids else []
    if not chosen and not again or args.system and not again:
        raise FlowError(f"Nothing called {args.id} to redo" + (" for one system" if args.system else ""))
    old = {} if args.system else {q: answers.pop(q) for q in chosen if q in answers}
    for k in list(state["findings"]):
        fid, _, system = k.partition("@")
        if fid in again and args.system in ("", system):
            old[k] = state["findings"].pop(k)
            reopen(state, finding_ids[fid]["shown_in"])
    return finish(cleared=old)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = run(sys.argv[1:])
        print(result if isinstance(result, str) else json.dumps(result, indent=2, ensure_ascii=False))
    except (FlowError, json.JSONDecodeError) as error:
        sys.exit(f"onboarding: {error}")
