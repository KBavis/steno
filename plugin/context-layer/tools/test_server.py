"""Run with: python3 -m unittest discover plugin/context-layer/tools"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class ServerTest(unittest.TestCase):
    def test_it_answers_over_stdio_and_survives_mistakes(self):
        calls = [("initialize", {}), ("tools/list", {}), ("nope", {}),
                 ("tools/call", {"name": "read", "arguments": {"id": "rules/none"}}),
                 ("tools/call", {"name": "search", "arguments": {"query": "x"}})]
        lines = ["not json", '{"jsonrpc":"2.0","method":"notifications/initialized"}'] + [
            json.dumps({"jsonrpc": "2.0", "id": n, "method": m, "params": p})
            for n, (m, p) in enumerate(calls)]
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, HERE / "server.py"], input="\n".join(lines),
                                  env={**os.environ, "STENO_ORG_DIR": folder},
                                  capture_output=True, text=True, timeout=20)
        bad, _, tools, unknown, missing, found = map(json.loads, done.stdout.splitlines())
        self.assertIn("error", bad)
        self.assertEqual([t["name"] for t in tools["result"]["tools"]],
                         ["search", "read", "record", "gaps", "confirm", "sync", "history", "remember", "request", "understand", "agree", "built",
                          "tested", "start_review", "finish_review", "hand_over", "status"])
        self.assertEqual(unknown["error"]["code"], -32601)
        self.assertTrue(missing["result"]["isError"])
        self.assertFalse(found["result"]["isError"])

    def test_a_wrong_input_is_explained_by_every_tool(self):
        sys.path.insert(0, str(HERE))
        import server
        for tool in server.TOOLS:
            with self.assertRaisesRegex(server.StoreError, "Unknown: ..nonsense"):
                server.call(tool["name"], {"nonsense": 1})

    def test_confirming_and_changing_settings_ask_the_person_first(self):
        def hook(tool, entry=None, **given):
            call = {"tool_name": f"mcp__plugin_steno_steno__{tool}",
                    "tool_input": {"id": entry, **given} if entry else given}
            return subprocess.run([sys.executable, HERE.parents[1] / "hooks/ask_person.py"],
                                  input=json.dumps(call), capture_output=True, text=True).stdout
        self.assertIn('"permissionDecision": "ask"', hook("confirm", "rules/a"))
        self.assertIn('"permissionDecision": "ask"', hook("record", "settings"))
        self.assertIn('"permissionDecision": "ask"', hook("record", "summary"))
        self.assertEqual(hook("record", "rules/a"), "")
        self.assertEqual(hook("remember", kind="area", name="Billing"), "")
        self.assertIn("Billing", hook("remember", kind="area", name="Billing", worst="Charged twice", confirmed_by="Sam"))
        ids = [f"rules/r{n}" for n in range(40)]
        reason = json.loads(hook("confirm", "rules/a", ids=ids))["hookSpecificOutput"]
        self.assertEqual(reason["permissionDecision"], "ask")
        listed = reason["permissionDecisionReason"].split("\n- ")
        self.assertIn("41 entries", listed[0])
        self.assertEqual(listed[1:], ["rules/a", *ids])


if __name__ == "__main__":
    unittest.main()
