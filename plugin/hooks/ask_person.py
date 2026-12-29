"""Make Claude Code ask before confirming an entry, or changing the settings or summary page."""
import json
import sys

call = json.load(sys.stdin)
name, entry = call.get("tool_name", ""), call.get("tool_input", {}).get("id")
if name.endswith("__confirm") or entry in ("settings", "summary"):
    reason = f"Steno needs your approval to {name.rsplit('__', 1)[-1]} '{entry}'."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
          "permissionDecision": "ask", "permissionDecisionReason": reason}}))
