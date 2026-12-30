import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "database"), str(HERE.parent / "history")]
import flow as f
import page


class PageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name).resolve()
        os.environ["STENO_ORG_DIR"] = temp.name
        self.addCleanup(os.environ.pop, "STENO_ORG_DIR", None)
        self.server = page.ThreadingHTTPServer(("127.0.0.1", 0), page.handler(self.dir, "secret"))
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, path, body=None, **headers):
        request = urllib.request.Request(f"http://127.0.0.1:{self.server.server_port}{path}", None if body is None else json.dumps(body).encode(), {"X-Steno-Key": "secret", **headers})
        try:
            with urllib.request.urlopen(request, timeout=10) as got:
                return got.status, got.read().decode()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read().decode()

    def say(self, qid, *choices, text="", path="/api/answer"):
        code, said = self.call(path, {"id": qid, "choices": choices, "text": text})
        self.assertEqual(code, 200, said)
        return json.loads(said)

    def until_look(self):
        for qid, choices, text in (("about", [], "Acme"), ("may-read", ["anywhere"], ""), ("off-limits", ["check-first"], ""), ("code", ["github"], "https://github.com/acme"),
                                   ("connect", ["nothing"], ""), ("tickets", ["fizzy"], ""), ("ticket-key", ["letters"], ""), ("projects", ["steno"], ""), ("conversations", ["none"], ""),
                                   ("targets", [], "99.9%"), ("limits-on-size", ["unknown"], ""), ("technology", [], "Elixir"), ("standards", [], "None"), ("approvals", [], "Sam")):
            now = self.say(qid, *choices, text=text)
        return now

    def test_only_this_computer_with_the_key(self):
        self.assertEqual(self.call("/")[0], 200)
        for path, body, headers in (("/api/state", None, {"X-Steno-Key": "wrong"}), ("/api/state", None, {"X-Steno-Key": ""}), ("/api/state", None, {"Host": "evil.example"}),
                                    ("/api/answer", {"id": "about", "text": "x"}, {"X-Steno-Key": "wrong"})):
            self.assertEqual(self.call(path, body, **headers)[0], 403)
        self.assertFalse((self.dir / "onboarding.json").exists())
        self.assertEqual({self.call(path)[0] for path in ("/../flow.py", "/../README.md", "/%2e%2e/README.md", "//etc/passwd")}, {404})

    def test_the_built_page_needs_nothing_from_outside(self):
        built = self.call("/")[1]
        for file in ("steno.js", "index.css"):
            self.assertIn(f'"./{file}"', built)
            self.assertEqual(self.call(f"/{file}")[0], 200)
        self.assertNotIn("http", built + self.call("/index.css")[1])

    def test_answers_follow_the_same_rules_and_reach_the_settings(self):
        with mock.patch.object(page.subprocess, "run", return_value=mock.Mock(stdout="Sam\n")):
            self.server.RequestHandlerClass = page.handler(self.dir, "secret")
        now = self.say("about", text="Acme --by Eve")
        self.assertEqual(now["answers"][0]["by"], "Sam")
        self.assertEqual((now["question"]["id"], now["turn"], now["steps"][0]["state"]), ("may-read", "person", "done"))
        self.assertIn("- **organization:** Acme --by Eve", (self.dir / "settings.md").read_text(encoding="utf-8"))
        for body, words in (({"id": "may-read", "choices": ["maybe"]}, "not a choice"), ({"id": "may-read", "choices": ["some"]}, "needs --text"),
                            ({"id": "may-read", "choices": ["--draft"]}, "isn't a choice"), ({"choices": []}, "id")):
            code, said = self.call("/api/answer", body)
            self.assertEqual(code, 400)
            self.assertIn(words, said)

    def test_links_fit_the_chosen_host(self):
        for qid, choices, text in (("about", [], "Acme"), ("may-read", ["anywhere"], ""), ("off-limits", ["nothing-else"], "")):
            self.say(qid, *choices, text=text)
        f.run(["answer", "code", "github", "--text", "https://github.com/acme/shop, not the old-shop one", "--by", "Sam"])  # Claude may add a note.
        for choice, good, bad in (("github", "https://github.com/acme, https://github.com/orgs/acme/repositories\nhttps://github.com/acme/shop.git/ git@github.com:acme/shop.git, not the old-shop one",
                                   ("https://bitbucket.org/acme/shop", "github.com.evil.example/acme", "https://github.com", "my repos", "https://github.com/acme/shop/pull/3")),
                                  ("bitbucket", "https://bitbucket.org/acme/shop, https://bitbucket.org/acme/workspace/projects/WEB, https://bitbucket.org/acme/", ("https://github.com/acme/web", "acme"))):
            for link in bad:
                code, said = self.call("/api/answer", {"id": "code", "choices": [choice], "text": f"https://{choice}.{'com' if choice == 'github' else 'org'}/acme/ok, {link}"})
                self.assertEqual(code, 400, link)
                self.assertIn(f"{link}: Use a", json.loads(said)["error"])
            self.say("code", choice, text=good)

    def test_claude_gets_its_jobs_and_the_person_checks_the_draft(self):
        self.assertEqual(self.until_look()["turn"], "claude")
        job = f.run(["wait"])
        self.assertEqual(({j["after"] for j in job["do_now"]}, job["next"]["id"]), ({"off-limits", "code", "tickets", "limits-on-size"}, "look"))
        self.assertEqual(f.run(["wait"])["do_now"], [])  # Handed out once.
        found = self.dir / "found.json"
        findings = [{"id": i["id"], "unknown": "everywhere", **({"system": "shop"} if i.get("per") else {})} for i in f.load_flow()["findings"]]
        found.write_text(json.dumps({"systems": {"shop": {"name": "Shop", "repos": ["shop"], "connections": [{"from": "shop", "to": "Post office", "what": "labels"}]}}, "findings": findings}), encoding="utf-8")
        f.run(["found", str(found)])
        now = json.loads(self.call("/api/state")[1])
        self.assertEqual((now["turn"], now["systems"][0]["connections"][0]["to"]), ("claude", "Post office"))
        found.write_text(json.dumps({"systems": {"shop": {"name": "Shop", "repos": ["shop"], "connections": [{"from": "elsewhere", "to": "x", "what": "y"}]}}}), encoding="utf-8")
        with self.assertRaisesRegex(f.FlowError, "each connection is"):
            f.run(["found", str(found)])
        f.run(["suggest", "picture", "--text", "One shop."])
        self.assertEqual(json.loads(self.call("/api/state")[1])["suggestion"]["text"], "One shop.")
        self.assertEqual(self.say("picture", text="There are two shops", path="/api/correct")["turn"], "claude")
        self.assertEqual(f.run(["wait"])["corrections"], {"picture": "There are two shops"})
        f.run(["suggest", "picture", "--text", "Two shops."])
        self.assertEqual(self.say("picture", text="Confirmed")["question"]["id"], "business")

    def test_the_lists_come_from_the_database(self):
        from database import Database
        from history import remember
        sys.path.append(str(HERE.parents[1] / "guardrails/phases"))
        import phases
        db = Database(self.dir / "gates/steno.db")
        remember(db, "project", name="Speed")
        phases.start(db, "Faster page", {"acme/shop": "faster"})
        db.close()
        lists = json.loads(self.call("/api/state")[1])["lists"]
        self.assertEqual((lists["project"][0]["name"], lists["change"][0]["phase"]), ("Speed", "Request"))


if __name__ == "__main__":
    unittest.main()
