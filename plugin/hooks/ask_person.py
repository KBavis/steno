"""Make Claude Code ask before confirming entries, or changing the settings or summary page."""
import json
import sys

call = json.load(sys.stdin)
name, given = call.get("tool_name", ""), call.get("tool_input", {})
several = given.get("ids") or []
# Name every entry, so nothing is approved unseen.
entries = [given.get("id"), *(several if isinstance(several, list) else [several])]
entries = list(dict.fromkeys(" ".join(str(e).split()) for e in entries if e))
if name.endswith("__confirm") or given.get("id") in ("settings", "summary"):
    action = name.rsplit("__", 1)[-1]
    if len(entries) > 1:
        reason = f"Steno needs your approval to {action} {len(entries)} entries:\n- " + "\n- ".join(entries)
    else:
        reason = f"Steno needs your approval to {action} '{''.join(entries)}'."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
          "permissionDecision": "ask", "permissionDecisionReason": reason}}))
