#!/usr/bin/env python3
"""Fixed rules that turn facts about a change into a suggested risk.

suggest: read facts as JSON on stdin and save the suggestion, without showing it.
reveal:  save the person's own call, then show the suggestion next to it.
"""
import argparse
import base64
import datetime
import json
import pathlib
import re
import sys

LOW_RISK_KINDS = {"comments-or-formatting", "tests-added", "tests-edited", "refactor"}
SIGN_OFF = {"database", "stored-data", "outsiders"}
ALWAYS_HIGH = {"infrastructure", "deploy", "alerts", "logging"}
LIBRARIES = {"version-update", "new-library"}
TOUCHES = SIGN_OFF | ALWAYS_HIGH | LIBRARIES | {"access", "classifier"}
EMPTY = "_Not filled in yet._"
NAMES = {"low": "low risk", "quick": "high risk, quick look", "deep": "high risk, deep look"}
ORDER = ["low", "quick", "deep"]


def judge_part(part, low_kinds):
    """Return (level, rule) for one part of the change. The first match wins."""
    touches = set(part.get("touches", []))
    if touches - TOUCHES:
        return "deep", f"unsure: unknown fact {sorted(touches - TOUCHES)}"
    if "classifier" in touches:
        return "deep", "changes the classifier, its rules, or the map of areas"
    if part.get("kind") in low_kinds and part.get("proof"):
        return "low", f"rule 1: proven {part['kind']} ({part['proof']})"
    if touches & SIGN_OFF:
        return "deep", f"rule 2: touches {', '.join(sorted(touches & SIGN_OFF))}; a person signs off"
    if "access" in touches:
        return "deep", "rule 4: affects who can get in or what they can see"
    if touches & ALWAYS_HIGH:
        return "deep", f"always high: touches {', '.join(sorted(touches & ALWAYS_HIGH))}"
    if "new-library" in touches:
        return "deep", "always high: a new outside library"
    if "version-update" in touches:
        if part.get("update_checked") is True:
            return "quick", "always high: a version update, checked and found not to break anything"
        return "deep", "always high: a version update that breaks something or wasn't fully checked"
    if part.get("kind") in ("tests-added", "tests-edited"):
        return "deep", "the tests may now catch less: nothing proves that no check was loosened"
    area = part.get("area") or {}
    if not area.get("name"):
        return "deep", "rule 3: the area isn't on the map"
    name = area["name"]
    if area.get("harm") == "serious":
        return "deep", f"rule 4: the worst case in {name} is serious"
    if area.get("notice") != "quick":
        return "deep", f"rule 4: a mistake in {name} could go unnoticed"
    if (area.get("status") == "confirmed" and area.get("source")
            and area.get("harm") == "limited" and area.get("fallback") is True):
        return "quick", f"rule 5: a person confirmed {name} as limited harm"
    return "deep", f"rule 6: {name} isn't confirmed as limited harm"


def judge(facts, low_kinds=LOW_RISK_KINDS):
    """Judge the whole change. Impact and open risks can raise the level, never lower it."""
    parts, reasons, levels = facts.get("parts") or [], [], []
    if not parts:
        levels.append("deep")
        reasons.append({"level": "deep", "why": "unsure: no parts were described"})
    for part in parts:
        level, why = judge_part(part, low_kinds)
        levels.append(level)
        reasons.append({"level": level, "why": why, "lines": part.get("lines", []),
                        "sources": part.get("sources", []), "not_found": part.get("not_found", [])})

    impact = facts.get("impact") or {}
    raises = []
    if impact.get("serious"):
        raises.append(("deep", f"rule 4: this change could cause: {', '.join(impact['serious'])}"))
    if impact.get("reach") not in ("none", "contained"):
        raises.append(("deep", f"the impact is {impact.get('reach') or 'unclear'}"))
    if impact.get("beyond_plan") is not False:
        raises.append(("deep", "the impact goes beyond the plan, or wasn't compared with it"))
    if facts.get("open_risks") != 0:
        raises.append(("quick", "an open risk needs a person's sign-off, or risks weren't counted"))
    for level, why in raises:
        levels.append(level)
        reasons.append({"level": level, "why": why, "sources": impact.get("sources", [])})

    locked = any(set(p.get("touches", [])) & (SIGN_OFF | {"classifier"}) for p in parts)
    return {"commit": facts.get("commit"), "level": max(levels, key=ORDER.index),
            "always_needs_person": locked, "impact": impact, "reasons": reasons}


def hidden_file(record):
    """Saved scrambled, so opening it by accident doesn't give the result away. It isn't a lock."""
    return record.with_name(f".{record.stem}.suggestion.txt")


def fill(text, heading, body):
    """Fill an empty section, or add below what an earlier commit left there."""
    pattern = re.compile(rf"(^## {re.escape(heading)}\n\n)(.*?)(?=\n+## |\s*\Z)", re.M | re.S)
    if not pattern.search(text):
        raise SystemExit(f"'{heading}' is missing. Put the heading back first.")
    return pattern.sub(lambda m: m[1] + (body if m[2].startswith(EMPTY) else f"{m[2]}\n\n{body}"),
                       text, count=1)


def refuse_if_judged(args):
    """One call per commit. A new commit is judged again."""
    if re.search(rf"^\*\*Suggested:\*\*.*`{re.escape(args.commit)}`", args.record.read_text(), re.M):
        raise SystemExit("The person has already judged this commit. Add a later event instead.")


def describe(suggestion):
    lines = [f"**Suggested:** {NAMES[suggestion['level']]}, for commit `{suggestion['commit']}`.", ""]
    for r in suggestion["reasons"]:
        lines.append(f"- {NAMES[r['level']]}: {r['why']}")
        for label, key in (("lines", "lines"), ("source", "sources"), ("not found", "not_found")):
            if r.get(key):
                lines.append(f"  - {label}: {'; '.join(r[key])}")
    return "\n".join(lines)


def suggest(args):
    message = "Suggestion saved and hidden. Ask the person for their own call first."
    try:
        facts = json.load(sys.stdin)
        suggestion = judge(facts)
    except (ValueError, TypeError, AttributeError, KeyError) as error:
        suggestion = {"commit": args.commit, "level": "deep", "always_needs_person": False,
                      "reasons": [{"level": "deep", "why": f"unsure: facts unreadable ({error})"}]}
        message = f"The facts couldn't be read, so the change wasn't judged ({error}). Fix them and run this again."
    if suggestion["commit"] != args.commit:
        raise SystemExit("The facts are for a different commit. Judge the change again.")
    refuse_if_judged(args)
    hidden_file(args.record).write_bytes(base64.b64encode(json.dumps(suggestion).encode()))
    print(message)


def reveal(args):
    hidden = hidden_file(args.record)
    if not hidden.exists():
        raise SystemExit("No suggestion saved yet.")
    suggestion = json.loads(base64.b64decode(hidden.read_bytes()))
    if suggestion["commit"] != args.commit:
        raise SystemExit("There is a newer commit. Judge the change again before asking the person.")
    refuse_if_judged(args)
    call = [f"**Own call, before seeing the suggestion:** {NAMES[args.call]}.",
            f"**Who and when:** {args.by}, {datetime.date.today()}.", f"**Why:** {args.why}"]
    if args.call == "low" and suggestion["always_needs_person"]:
        call.append("This kind of change always needs a person's sign-off, so it can't be lowered.")
    if args.call != suggestion["level"]:
        call.append("The two disagree. Neither is right by default: settle it by what the change affects.")
    text = fill(args.record.read_text(), "8. Person's decision", "\n\n".join(call))
    text = fill(text, "7. Classification", describe(suggestion))
    args.record.write_text(text)
    print(describe(suggestion))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for name, action in (("suggest", suggest), ("reveal", reveal)):
        command = commands.add_parser(name)
        command.set_defaults(action=action)
        command.add_argument("--record", type=pathlib.Path, required=True)
        command.add_argument("--commit", required=True)
        if name == "reveal":
            command.add_argument("--call", choices=ORDER, required=True)
            command.add_argument("--by", required=True)
            command.add_argument("--why", required=True)
    args = parser.parse_args()
    args.action(args)


if __name__ == "__main__":
    main()
