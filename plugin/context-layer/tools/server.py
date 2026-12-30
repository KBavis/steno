"""The Steno MCP server, over stdio: five tools for the organization folder, three for its history, and nine that move a change through its phases. Needs Python 3.9+ and nothing else."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "guardrails/gates"))
import tools as gates  # noqa: E402
import history_tools  # noqa: E402
from store import KINDS, PILLARS, Store, StoreError  # noqa: E402

TEXT = {"type": "string"}


def tool(name, description, properties, required=(), read_only=False):
    return {"name": name, "description": description, "annotations": {"readOnlyHint": read_only},
            "inputSchema": {"type": "object", "properties": properties,
                            "required": list(required), "additionalProperties": False}}


TOOLS = [
    tool("search", "Find what is known about the organization. Every word must match, so search one word at a time. "
         "Results say whether each entry is confirmed by a person or still a guess.",
         {"query": TEXT, "pillar": {"enum": list(PILLARS)},
          "project": {**TEXT, "description": "The project's short name, such as add-gift-cards"},
          "status": {"enum": ["guess", "confirmed"]}, "limit": {"type": "integer"}}, read_only=True),
    tool("read", "Open one entry by its id. A project also lists its decisions and changes. "
         "'summary' and 'settings' open those pages.", {"id": TEXT}, ["id"], read_only=True),
    tool("record", "Add an entry (title and pillar), or update one (id). It is saved as a guess "
         "until a person confirms it. Never include passwords, keys, or personal data.",
         {"id": {**TEXT, "description": "Only to update. Also 'summary' or 'settings'"},
          "title": TEXT, "pillar": {"enum": list(PILLARS)},
          "kind": {"enum": list(KINDS), "description": "Required for history, and only for history"},
          "project": {**TEXT, "description": "Short name of the project a decision or change is in"},
          "body": {**TEXT, "description": "Markdown. Replaces the whole body, or one section"},
          "section": {**TEXT, "description": "Change only the part under this '## ' heading"},
          "append": {"type": "boolean", "description": "Add to the section, not replace it"},
          "source": {**TEXT, "description": "A link, or the person who said it"},
          "by": {**TEXT, "description": "Who is writing this"}}, ["body"]),
    tool("gaps", "List what is still missing, add a gap, or close one with the entry that fills it.",
         {"action": {"enum": ["list", "add", "close"]},
          "missing": TEXT, "part": {**TEXT, "description": "Such as rules or history"},
          "who": {**TEXT, "description": "Who might know"},
          "gap": {**TEXT, "description": "The gap to close, such as G3"},
          "entry": {**TEXT, "description": "The id of the entry that fills it"}}, ["action"]),
    tool("confirm", "Mark entries as checked by a person. Only ones that person has read. "
         "If any id is wrong, nothing is confirmed.",
         {"id": TEXT, "ids": {"type": "array", "items": TEXT, "minItems": 1,
                              "description": "Several entries, approved together"},
          "by": {**TEXT, "description": "The person who checked them"}}, ["by"]),
    *history_tools.TOOLS,
    *gates.TOOLS,
]


def call(name, arguments):
    schema = next((t["inputSchema"] for t in TOOLS if t["name"] == name), None)
    if not schema:
        raise StoreError(f"There is no tool called '{name}'.")
    unknown = set(arguments) - set(schema["properties"])
    missing = set(schema.get("required", ())) - set(arguments)
    if unknown or missing:
        raise StoreError(f"Unknown: {sorted(unknown)}. Missing: {sorted(missing)}.")
    ours = {**gates.CALLS, **history_tools.CALLS}
    if name in ours:
        return ours[name](**arguments)
    return getattr(Store(os.environ.get("STENO_ORG_DIR")), name)(**arguments)


def handle(message):
    method, params = message.get("method"), message.get("params") or {}
    if method == "initialize":
        return {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}}, "serverInfo": {"name": "steno", "version": "0.3.0"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        try:
            result = call(params.get("name"), params.get("arguments") or {})
            text, failed = json.dumps(result, ensure_ascii=False, indent=2), False
        except StoreError as error:
            text, failed = str(error), True
        except Exception as error:  # One bad call must not stop the server.
            text, failed = f"Unexpected {type(error).__name__}: {error}", True
        return {"content": [{"type": "text", "text": text}], "isError": failed}
    return None


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        if not line.strip():
            continue
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            message = json.loads(line)
            if "id" not in message:
                continue
            reply["id"], result = message["id"], handle(message)
            if result is None:
                reply["error"] = {"code": -32601, "message": "Method not found"}
            else:
                reply["result"] = result
        except (ValueError, TypeError, AttributeError):
            reply["error"] = {"code": -32700, "message": "Invalid message"}
        print(json.dumps(reply, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
