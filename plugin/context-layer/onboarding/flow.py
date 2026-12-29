#!/usr/bin/env python3
"""Runs the onboarding questions in questions.json.

Picks the next question, checks and saves each answer, and rewrites the
onboarding part of settings.md. Needs only Python 3.

  flow.py next                      the next question, or done
  flow.py show ID                   one question, with its current answer
  flow.py answer ID [CHOICE ...] [--text TEXT] --by NAME
  flow.py redo ID_OR_SECTION        clear one part so it's asked again
  flow.py status                    what's answered, open, and missing
  flow.py check                     check questions.json itself

Every question also accepts the choices "other" (with --text) and "unknown".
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


def next_question(flow, answers):
    if stopped(flow, answers):
        return None
    return next((q for q in ordered(flow)
                 if q["id"] not in answers and applies(q, answers)), None)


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


def outcome(flow, answers):
    """Work out every setting and gap from the answers alone."""
    settings, gaps = {}, []
    for q in flow["questions"]:
        answer = answers.get(q["id"])
        if not answer or not applies(q, answers):
            if q.get("always"):  # fixed limits hold even while a question is being redone
                settings[q["setting"]] = "; ".join(q["always"])
            continue
        text, choices = answer.get("text", ""), answer["choices"]
        values = list(q.get("always", []))
        values += [o["set"] for o in picked(q, answer) if o.get("set")]
        if text and q["kind"] != "step":
            values.append(text)
        for o in picked(q, answer):
            if o.get("gap"):
                gaps.append({"id": q["id"], "gap": o["gap"]})
        if "unknown" in choices:
            gaps.append({"id": q["id"], "gap": f"Nobody knew: {q['ask']}"})
        if "other" in choices and q.get("other") != "setting":
            gaps.append({"id": q["id"], "gap": f"Not supported yet: {text}"})
        if q.get("setting"):
            settings[q["setting"]] = "; ".join(values) or "unknown"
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


def load_answers(folder):
    path = folder / "onboarding.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save(folder, flow, answers):
    path = folder / "settings.md"
    old = path.read_text(encoding="utf-8") if path.exists() else "# Settings\n"
    settings, _ = outcome(flow, answers)
    lines = [START, "<!-- Written by onboarding. Change an answer there, not here. -->", ""]
    lines += [f"- **{key}:** {one_line(value)}" for key, value in settings.items()]
    block = "\n".join(lines + ["", END])
    if START in old and END in old:
        new = old[:old.index(START)] + block + old[old.index(END) + len(END):]
    else:
        new = old.rstrip() + "\n\n" + block + "\n"
    write(folder / "onboarding.json", json.dumps(answers, indent=2, ensure_ascii=False) + "\n")
    write(path, new)


def describe(question, answers, flow):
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
    if question["id"] in answers:
        shown["current_answer"] = answers[question["id"]]
    return shown


def check_flow(flow):
    problems, seen = [], set()
    sections = {s["id"] for s in flow["sections"]}
    order = {q["id"]: i for i, q in enumerate(ordered(flow) + ordered(flow, "later"))}
    questions = by_id(flow)
    if len(questions) != len(flow["questions"]):
        problems.append("two questions share an id")
    if questions.keys() & sections - {"look", "test"}:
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
        conditions = [q.get("ask_if", {}), q.get("ask_unless", {})]
        conditions += [o.get("only_if", {}) for o in q.get("options", [])]
        for condition in conditions:
            for other, wanted in condition.items():
                allowed = {o["value"] for o in questions.get(other, {}).get("options", [])}
                if not set(wanted) <= allowed:
                    problems.append(f"{qid}: depends on a missing answer to {other}")
                elif order.get(other, 0) >= order.get(qid, 0):
                    problems.append(f"{qid}: is asked before {other}, which it depends on")
    return problems


def run(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["next", "show", "answer", "redo", "status", "check"])
    parser.add_argument("id", nargs="?")
    parser.add_argument("choices", nargs="*")
    parser.add_argument("--text", default="")
    parser.add_argument("--by", default="")
    args = parser.parse_args(argv)
    flow = load_flow()
    if args.command == "check":
        problems = check_flow(flow)
        if problems:
            raise FlowError("\n".join(problems))
        return {"ok": True, "questions": len(flow["questions"])}

    folder = org_dir()
    answers, questions = load_answers(folder), by_id(flow)
    if args.command in ("show", "answer") and args.id not in questions:
        raise FlowError(f"No question called {args.id}")
    if args.command == "show":
        return describe(questions[args.id], answers, flow)
    if args.command == "answer":
        question = questions[args.id]
        stop = stopped(flow, answers)
        if stop and stop["id"] != args.id:
            raise FlowError(f"Setup is stopped at {stop['id']}. Answer that first")
        if not applies(question, answers):
            raise FlowError(f"{args.id} doesn't apply, given the earlier answers")
        if not args.by.strip():
            raise FlowError("Say who answered with --by")
        check_answer(question, args.choices, args.text.strip(), answers)
        answers[args.id] = {"choices": args.choices, "text": args.text.strip(),
                            "by": args.by.strip(), "on": datetime.date.today().isoformat()}
        drop_stale(flow, answers)
        save(folder, flow, answers)
        gaps = [g for g in outcome(flow, answers)[1] if g["id"] == args.id]
        then = [o["then"] for o in picked(question, answers[args.id]) if o.get("then")]
        return {"saved": args.id, "do_now": then, "add_gaps": gaps,
                "next": describe(next_question(flow, answers), answers, flow)}
    if args.command == "redo":
        ids = [q["id"] for q in flow["questions"] if args.id in (q["id"], q["section"])]
        if not ids:
            raise FlowError(f"No question or section called {args.id}")
        old = {i: answers.pop(i) for i in ids if i in answers}
        drop_stale(flow, answers)
        save(folder, flow, answers)
        return {"cleared": old, "ask_again": ids}
    settings, gaps = outcome(flow, answers)
    if args.command == "status":
        return {"answered": list(answers), "settings": settings, "gaps": gaps,
                "still_to_ask": [q["id"] for q in ordered(flow) if q["id"] not in answers and applies(q, answers)],
                "next": describe(next_question(flow, answers), answers, flow)}
    return describe(next_question(flow, answers), answers, flow)


def drop_stale(flow, answers):
    """Forget answers that an earlier change made wrong, so they're asked again."""
    for q in ordered(flow) + ordered(flow, "later"):
        answer = answers.get(q["id"])
        if not answer:
            continue
        fits = {o["value"] for o in options(q, answers)} | {"other", "unknown"}
        if not applies(q, answers) or set(answer["choices"]) - fits:
            del answers[q["id"]]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2, ensure_ascii=False))
    except (FlowError, json.JSONDecodeError) as error:
        sys.exit(f"onboarding: {error}")
