#!/usr/bin/env python3
"""Runs the onboarding questions in questions.json.

Picks the next question, checks and saves each answer, and rewrites the
onboarding part of settings.md. Needs only Python 3.

  flow.py next                      the next question, or done
  flow.py show ID                   one question, with its current answer
  flow.py answer ID [CHOICE ...] [--text TEXT] [--system ID,ID|all] --by NAME
  flow.py system ID --name NAME --repos REPO,REPO --by NAME
                                    add a system, or change its name or repos
  flow.py drop-system ID            remove a system and its answers
  flow.py redo ID_OR_SECTION [--system ID,ID]
                                    clear one part so it's asked again
  flow.py status                    what's answered, open, and missing
  flow.py check                     check questions.json itself

Every question also accepts the choices "other" (with --text) and "unknown".
A question with per=system needs one answer for each system. They're saved as
ID@SYSTEM, and one answer can cover several systems at once.
"""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
START, END = "<!-- steno onboarding: start -->", "<!-- steno onboarding: end -->"
KINDS = {"one", "many", "draft", "step"}


class FlowError(Exception):
    pass


def load_flow(path=HERE / "questions.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def by_id(flow):
    return {q["id"]: q for q in flow["questions"]}


def ordered(flow, when="start"):
    return [q for s in flow["sections"] if s["when"] == when
            for q in flow["questions"] if q["section"] == s["id"]]


def matches(condition, answers):
    return all(set(answers.get(q, {}).get("choices", [])) & set(values)
               for q, values in condition.items())


def applies(question, answers):
    if "ask_if" in question and not matches(question["ask_if"], answers):
        return False
    return not ("ask_unless" in question and matches(question["ask_unless"], answers))


def key(question, system):
    return f"{question['id']}@{system}" if system else question["id"]


def view(answers, system):
    """The answers as one system sees them: its own, and the organization's."""
    if not system:
        return answers
    own = {k.rpartition("@")[0]: v for k, v in answers.items() if k.endswith("@" + system)}
    return {k: v for k, v in answers.items() if "@" not in k} | own


def targets(question, answers, systems):
    """Who the question is for: the systems it fits, or None for the organization."""
    who = systems if question.get("per") == "system" else [None]
    return [s for s in who if applies(question, view(answers, s))]


def waiting(question, answers, systems):
    return [s for s in targets(question, answers, systems) if key(question, s) not in answers]


def options(question, answers):
    """The choices that fit. If a tool isn't one we know, only the general ones do."""
    return [o for o in question.get("options", [])
            if "only_if" not in o or matches(o["only_if"], answers)]


def picked(question, answer):
    """The options an answer stands for, with "unknown" read as its safe choice."""
    values = [question.get("unknown", v) if v == "unknown" else v for v in answer["choices"]]
    return [o for o in question.get("options", []) if o["value"] in values]


def stopped(flow, answers):
    for q in flow["questions"]:
        answer = answers.get(q["id"])
        if not answer:
            continue
        if "unknown" in answer["choices"] and q.get("unknown") == "stop":
            return q
        if q.get("unknown") == "stop" and "other" in answer["choices"]:
            return q
        if any(o.get("stop") for o in picked(q, answer)):
            return q
    return None


def next_question(flow, answers, systems):
    if stopped(flow, answers):
        return None
    return next((q for q in ordered(flow) if waiting(q, answers, systems)), None)


def check_answer(question, choices, text, answers):
    qid, kind = question["id"], question["kind"]
    if re.search(r"https?://[^/\s]+@", text):
        raise FlowError(f"{qid}: that link has a login in it. Use the plain link")
    if len(set(choices)) != len(choices):
        raise FlowError(f"{qid}: the same choice was given twice")
    if kind in ("draft", "step"):
        if set(choices) - {"unknown"}:
            raise FlowError(f"{qid}: this one isn't multiple choice. Use --text, or unknown")
        if not choices and not text:
            raise FlowError(f"{qid}: say what was confirmed with --text, or answer unknown")
        return
    known = {o["value"]: o for o in options(question, answers)}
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


def outcome(flow, answers, systems):
    """Work out every setting and gap from the answers alone. Settings are kept per system, with None for the organization."""
    settings, gaps = {None: {}} | {s: {} for s in systems}, []
    for q in flow["questions"]:
        who = targets(q, answers, systems)
        if q.get("always"):  # fixed limits hold even while the question is being redone
            settings[None][q["setting"]] = "; ".join(q["always"])
        for system in who:
            answer = answers.get(key(q, system))
            if not answer:
                continue
            text, choices = answer.get("text", ""), answer["choices"]
            found = [o["gap"] for o in picked(q, answer) if o.get("gap")]
            if "unknown" in choices:
                found.append(f"Nobody knew: {q['ask']}")
            if "other" in choices and q.get("other") != "setting":
                found.append(f"Not supported yet: {text}")
            gaps += [{"id": q["id"], "gap": g} | ({"system": system} if system else {}) for g in found]
            values = list(q.get("always", [])) + [o["set"] for o in picked(q, answer) if o.get("set")]
            if text and q["kind"] != "step":
                values.append(text)
            if q.get("setting"):
                settings[system][q["setting"]] = "; ".join(values) or "unknown"
    return settings, gaps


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


def load_state(folder):
    path = folder / "onboarding.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if "answers" not in data:  # the first version kept only answers
        data = {"answers": data}
    return data["answers"], data.get("systems", {})


def adopt_old_answers(flow, answers, systems):
    """The first version asked everything once. With one system, those answers are that system's."""
    for q in flow["questions"]:
        if q.get("per") != "system" or q["id"] not in answers or "system-list" not in answers:
            continue
        if len(systems) == 1:
            answers.setdefault(key(q, next(iter(systems))), answers.pop(q["id"]))
        elif not waiting(q, answers, systems):
            del answers[q["id"]]


def save(folder, flow, answers, systems):
    adopt_old_answers(flow, answers, systems)
    drop_stale(flow, answers, systems)
    path = folder / "settings.md"
    old = path.read_text(encoding="utf-8") if path.exists() else "# Settings\n"
    settings, _ = outcome(flow, answers, systems)
    lines = [START, "<!-- Written by onboarding. Change an answer there, not here. -->", ""]
    lines += [f"- **{name}:** {one_line(value)}" for name, value in settings[None].items()]
    for system, info in systems.items():
        lines += ["", f"## System: {one_line(info['name'])}", "", f"- **repos:** {one_line(', '.join(info['repos']))}"]
        lines += [f"- **{name}:** {one_line(value)}" for name, value in settings[system].items()]
    block = "\n".join(lines + ["", END])
    if START in old and END in old:
        new = old[:old.index(START)] + block + old[old.index(END) + len(END):]
    else:
        new = old.rstrip() + "\n\n" + block + "\n"
    write(folder / "onboarding.json",
          json.dumps({"systems": systems, "answers": answers}, indent=2, ensure_ascii=False) + "\n")
    write(path, new)


def describe(question, answers, systems, flow):
    if question is None:
        stop = stopped(flow, answers)
        if stop:
            return {"stopped": stop["id"], "why": "Claude may not read this organization's information yet. Connect nothing."}
        return {"done": True, "ask_later": [{"id": q["id"], "when": q.get("when", ""), "ask": q["ask"]}
                                            for q in ordered(flow, "later") if q["id"] not in answers]}
    shown = {k: v for k, v in question.items() if k not in ("options", "ask_if", "ask_unless")}
    if question["kind"] in ("one", "many"):
        shown["options"] = [{k: v for k, v in o.items() if k != "only_if"}
                            for o in options(question, answers)]
    if question.get("per") == "system":
        shown["for_systems"] = {s: systems[s] for s in waiting(question, answers, systems)}
        if len(shown["for_systems"]) > 1:
            shown["how"] = ("Show your guess for every system in one question. Save the ones that share an answer "
                            "together with --system, or use --system all.")
        current = {s: answers[key(question, s)] for s in systems if key(question, s) in answers}
        if current:
            shown["current_answers"] = current
        if question["id"] in answers:
            shown["earlier_answer"] = answers[question["id"]]
    elif question["id"] in answers:
        shown["current_answer"] = answers[question["id"]]
    if question["id"] == "system-list":
        shown["systems"] = systems
    return shown


def check_flow(flow):
    problems, seen = [], set()
    sections = {s["id"] for s in flow["sections"]}
    order = {q["id"]: i for i, q in enumerate(ordered(flow) + ordered(flow, "later"))}
    questions = by_id(flow)
    if len(questions) != len(flow["questions"]):
        problems.append("two questions share an id")
    if questions.keys() & sections - {"look", "summary", "test"}:
        problems.append("a question and a section share an id")
    for q in flow["questions"]:
        qid = q["id"]
        if q["section"] not in sections:
            problems.append(f"{qid}: unknown section {q['section']}")
        if q["kind"] not in KINDS:
            problems.append(f"{qid}: unknown kind {q['kind']}")
        if q.get("setting") in seen:
            problems.append(f"{qid}: setting {q['setting']} is used twice")
        seen.add(q.get("setting") or qid)
        values = [o["value"] for o in q.get("options", [])]
        if q["kind"] in ("one", "many") and not values:
            problems.append(f"{qid}: has no options")
        if q.get("unknown") not in (None, "stop", *values):
            problems.append(f"{qid}: unknown points at a missing option")
        if q.get("per") == "system" and (q.get("always") or q.get("unknown") == "stop"):
            problems.append(f"{qid}: a fixed limit or a stop must be for the whole organization")
        conditions = [q.get("ask_if", {}), q.get("ask_unless", {})]
        conditions += [o.get("only_if", {}) for o in q.get("options", [])]
        for condition in conditions:
            for other, wanted in condition.items():
                if questions.get(other, {}).get("per") and not q.get("per"):
                    problems.append(f"{qid}: is asked once, but depends on {other}, which is per system")
                allowed = {o["value"] for o in questions.get(other, {}).get("options", [])}
                if not set(wanted) <= allowed:
                    problems.append(f"{qid}: depends on a missing answer to {other}")
                elif order.get(other, 0) >= order.get(qid, 0):
                    problems.append(f"{qid}: is asked before {other}, which it depends on")
    return problems


def choose_systems(question, raw, answers, systems):
    """Turn --system into the systems an answer is for."""
    if question.get("per") != "system":
        if raw:
            raise FlowError(f"{question['id']} is asked once for the organization. Leave out --system")
        return [None]
    if not systems:
        raise FlowError("Add the systems first, with: flow.py system ID --name NAME --repos REPO,REPO --by NAME")
    fits, still = targets(question, answers, systems), waiting(question, answers, systems)
    if raw == "all":
        if not still:
            raise FlowError(f"Every system has an answer to {question['id']}. Name the ones to change")
        return still
    if not raw and len(systems) == 1:
        raw = next(iter(systems))
    names = split(raw)
    if not names:
        raise FlowError(f"Say which systems this is for with --system: {', '.join(still or fits)}, or all")
    for name in names:
        if name not in systems:
            raise FlowError(f"No system called {name}. There is {', '.join(systems)}")
        if name not in fits:
            raise FlowError(f"{question['id']} doesn't apply to {name}, given the earlier answers")
    return names


def split(raw):
    return list(dict.fromkeys(part.strip() for part in raw.split(",") if part.strip()))


def add_system(name, args, systems):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name or "") or name == "all":
        raise FlowError("Give the system a short id, in lower case with dashes, such as online-shop")
    old = systems.get(name, {})
    title, repos = args.name.strip() or old.get("name"), split(args.repos) or old.get("repos")
    if not title or not repos:
        raise FlowError("A system needs --name and --repos")
    if any(re.search(r"https?://[^/\s]+@", r) for r in repos):
        raise FlowError("A repo link has a login in it. Use the plain link")
    systems[name] = {"name": title, "repos": repos, "by": args.by.strip(),
                     "on": datetime.date.today().isoformat()}


def run(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["next", "show", "answer", "system", "drop-system", "redo", "status", "check"])
    parser.add_argument("id", nargs="?")
    parser.add_argument("choices", nargs="*")
    for option in ("--text", "--by", "--system", "--name", "--repos"):
        parser.add_argument(option, default="")
    args = parser.parse_args(argv)
    flow = load_flow()
    if args.command == "check":
        problems = check_flow(flow)
        if problems:
            raise FlowError("\n".join(problems))
        return {"ok": True, "questions": len(flow["questions"])}

    folder = org_dir()
    (answers, systems), questions = load_state(folder), by_id(flow)

    def up_next():
        return describe(next_question(flow, answers, systems), answers, systems, flow)

    if args.command in ("show", "answer") and args.id not in questions:
        raise FlowError(f"No question called {args.id}")
    if args.command in ("answer", "system") and not args.by.strip():
        raise FlowError("Say who answered with --by")
    if args.command == "show":
        return describe(questions[args.id], answers, systems, flow)
    if args.command == "answer":
        question = questions[args.id]
        stop = stopped(flow, answers)
        if stop and stop["id"] != args.id:
            raise FlowError(f"Setup is stopped at {stop['id']}. Answer that first")
        who = choose_systems(question, args.system.strip(), answers, systems)
        if who == [None] and not applies(question, answers):
            raise FlowError(f"{args.id} doesn't apply, given the earlier answers")
        if args.id == "system-list" and not systems:
            raise FlowError("Add each system first, with: flow.py system ID --name NAME --repos REPO,REPO --by NAME")
        saved = {"choices": args.choices, "text": args.text.strip(),
                 "by": args.by.strip(), "on": datetime.date.today().isoformat()}
        for system in who:
            check_answer(question, args.choices, saved["text"], view(answers, system))
        answers.update({key(question, system): dict(saved) for system in who})
        save(folder, flow, answers, systems)
        gaps = [g for g in outcome(flow, answers, systems)[1]
                if g["id"] == args.id and g.get("system") in who]
        then = [o["then"] for o in picked(question, saved) if o.get("then")]
        return {"saved": [key(question, system) for system in who], "do_now": then, "add_gaps": gaps, "next": up_next()}
    if args.command == "system":
        if stopped(flow, answers):
            raise FlowError("Setup is stopped. Answer the limits first")
        add_system(args.id, args, systems)
        save(folder, flow, answers, systems)
        return {"systems": systems, "next": up_next()}
    if args.command == "drop-system":
        if args.id not in systems:
            raise FlowError(f"No system called {args.id}")
        gone = {args.id: systems.pop(args.id)}
        gone |= {k: answers.pop(k) for k in list(answers) if k.endswith("@" + args.id)}
        if not systems:
            answers.pop("system-list", None)
        save(folder, flow, answers, systems)
        return {"removed": gone, "next": up_next()}
    if args.command == "redo":
        found = [q for q in flow["questions"] if args.id in (q["id"], q["section"])]
        only = split(args.system)
        if set(only) - set(systems):
            raise FlowError(f"There is no such system. There is {', '.join(systems)}")
        if only:
            found = [q for q in found if q.get("per") == "system"]
        if not found:
            raise FlowError(f"No question or section called {args.id}" + (" that's asked per system" if only else ""))
        keys = [key(q, s) for q in found for s in ((only or systems) if q.get("per") == "system" else [None])]
        old = {k: answers.pop(k) for k in keys if k in answers}
        save(folder, flow, answers, systems)
        return {"cleared": old, "ask_again": [q["id"] for q in found]}
    if args.command == "status":
        settings, gaps = outcome(flow, answers, systems)
        return {"answered": list(answers), "settings": settings.pop(None), "systems": {
                    s: {"name": systems[s]["name"], "repos": systems[s]["repos"], "settings": settings[s]} for s in systems},
                "gaps": gaps, "next": up_next(),
                "still_to_ask": [key(q, s) for q in ordered(flow) for s in waiting(q, answers, systems)]}
    return up_next()


def drop_stale(flow, answers, systems):
    """Forget answers that an earlier change made wrong, so they're asked again."""
    for q in ordered(flow) + ordered(flow, "later"):
        for system in (systems if q.get("per") == "system" else [None]):
            answer, seen = answers.get(key(q, system)), view(answers, system)
            fits = {o["value"] for o in options(q, seen)} | {"other", "unknown"}
            if answer and (not applies(q, seen) or set(answer["choices"]) - fits):
                del answers[key(q, system)]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2, ensure_ascii=False))
    except (FlowError, json.JSONDecodeError) as error:
        sys.exit(f"onboarding: {error}")
