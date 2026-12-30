"""Make Claude Code ask before building a change, confirming entries, or changing the settings or summary page."""
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / part) for part in ("guardrails/gates", "context-layer/tools")]


def before():
    """The change's title and first rating, worked out here so the person doesn't depend on an agent's word."""
    try:
        import tools
        change = tools.one(given.get("change"))
        rating = tools.first_rating(change, given.get("files"))[1]
        why = "; ".join(dict.fromkeys(r["why"] + (f" ({r['detail']})" if r["detail"] else "") for r in rating["reasons"])) or "no rule was set off"
        return [("Change", f"{change.id}, {change.title}"), ("Files", ", ".join(given["files"])), ("First rating", f"{rating['rating']}. {why}")]
    except Exception as error:  # Still ask. The tool itself refuses what it can't use.
        return [("Change", given.get("change")), ("First rating", f"couldn't be worked out: {error}")]


call = json.load(sys.stdin)
name, given = call.get("tool_name", ""), call.get("tool_input", {})
several = given.get("ids") or []
# Name every entry, so nothing is approved unseen.
entries = [given.get("id"), *(several if isinstance(several, list) else [several])]
entries = list(dict.fromkeys(" ".join(str(e).split()) for e in entries if e))
reason = ""
if name.endswith("__agree"):
    said = [(label, given.get(key, "")) for label, key in (("Goal", "goal"), ("Done when", "done_when"), ("Plan", "plan"), ("Edge cases", "edge_cases"),
                                                           ("Tests", "tests"), ("Undo", "undo"))]
    reason = "\n".join(["Steno: build this?", *(f"{label}: {' '.join(str(text).split())}" for label, text in [*before(), *said])])
elif name.endswith("__hand_over"):
    reason = "\n".join(["Steno: save this as your decision?", *(f"{label}: {' '.join(str(given.get(key) or 'not given').split())}" for label, key in (
        ("Change", "change"), ("Decision", "decision"), ("Your reason", "reason"), ("How closely you'd look", "call")))])
elif name.endswith("__remember"):
    if given.get("confirmed_by"):
        reason = "\n".join(["Steno: is this right?", *(f"{key.replace('_', ' ').capitalize()}: {', '.join(value) if isinstance(value, list) else value}" for key, value in given.items())])
elif name.endswith("__confirm") or given.get("id") in ("settings", "summary"):
    action = name.rsplit("__", 1)[-1]
    if len(entries) > 1:
        reason = f"Steno needs your approval to {action} {len(entries)} entries:\n- " + "\n- ".join(entries)
    else:
        reason = f"Steno needs your approval to {action} '{''.join(entries)}'."
if reason:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
          "permissionDecision": "ask", "permissionDecisionReason": reason}}))
