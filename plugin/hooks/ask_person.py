"""Make Claude Code ask the person before confirming an entry or changing the settings page."""
import json
import sys

call = json.load(sys.stdin)
name, entry = call.get("tool_name", ""), call.get("tool_input", {}).get("id")
if name.endswith("__confirm") or entry == "settings":
    reason = f"Steno needs your approval to {name.rsplit('__', 1)[-1]} '{entry}'."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
          "permissionDecision": "ask", "permissionDecisionReason": reason}}))
