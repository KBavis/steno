import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import flow as f

SHOP = {"shop": {"name": "Shop", "repos": ["shop-web", "shop-api"]}}
STOCK = {"stock": {"name": "Stock", "repos": ["stock-app"]}}


class FlowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        os.environ["STENO_ORG_DIR"] = temp.name
        self.addCleanup(os.environ.pop, "STENO_ORG_DIR", None)

    def say(self, qid, *choices, text=""):
        return f.run(["answer", qid, *choices, "--text", text, "--by", "Sam"])

    def found(self, systems=None, findings=()):
        path = self.dir / "found.json"
        path.write_text(json.dumps({"systems": systems or {}, "findings": list(findings)}), encoding="utf-8")
        return f.run(["found", str(path)])

    def settings(self):
        return (self.dir / "settings.md").read_text(encoding="utf-8")

    ANSWERS = {
        "about": ([], "Acme, sells garden tools"), "may-read": (["anywhere"], ""), "off-limits": (["nothing-else"], ""),
        "code": (["github"], "https://example.com/acme"), "connect": (["aws"], ""), "tickets": (["github"], ""),
        "ticket-key": (["hash", "letters"], ""), "projects": (["steno"], ""), "conversations": (["none"], ""), "targets": ([], "Up 99.9% of the time"),
        "limits-on-size": (["unknown"], ""), "technology": ([], "Only Elixir and Go"), "standards": ([], "Ticket number in the branch name"), "approvals": ([], "Sam, for the database"),
        "which-rules": (["soc2"], ""),
    }

    def start(self):
        for qid, (choices, text) in self.ANSWERS.items():
            if qid != "which-rules":
                self.say(qid, *choices, text=text)

    def everything(self, *systems):
        """One finding for every item, for these systems."""
        for item in f.load_flow()["findings"]:
            for system in systems if item.get("per") else [None]:
                extra = {"choice": "after-merge"} if item.get("options") else {"text": f"the {item['id']}"}
                yield {"id": item["id"], "source": "README.md"} | extra | ({"system": system} if system else {})

    def walk(self):
        """Do everything still open, and return the ids in order."""
        done, step = [], f.run(["next"])
        while "id" in step:
            done.append(step["id"])
            if step["kind"] == "find":
                step = self.found(SHOP, self.everything("shop"))["next"]
            else:
                choices, text = self.ANSWERS.get(step["id"], ([], "fine"))
                step = self.say(step["id"], *choices, text=text)["next"]
        self.assertTrue(step["done"])
        return done

    def test_question_file_is_valid(self):
        self.assertEqual(f.check_flow(f.load_flow()), [])

    def test_full_path(self):
        self.assertEqual(self.walk(), ["about", "may-read", "off-limits", "code", "connect", "tickets", "ticket-key", "projects", "conversations",
                                       "targets", "limits-on-size", "technology", "standards", "approvals", "look",
                                       "picture", "business", "which-rules", "summary", "test"])
        self.assertIn("- **hosting:** the hosting (from README.md)", self.settings())
        self.assertNotIn("Not confirmed", self.settings())

    def test_nothing_is_read_before_the_limits_and_links(self):
        self.say("about", text="Acme")
        with self.assertRaises(f.FlowError):
            self.found(SHOP)
        self.say("may-read", "no")
        with self.assertRaises(f.FlowError):
            self.found(SHOP)

    def test_stops_when_reading_is_not_allowed(self):
        self.say("about", text="Acme")
        for choice in ("no", "unknown"):
            self.assertEqual(self.say("may-read", choice)["next"]["stopped"], "may-read")
        self.say("may-read", "other", text="ask legal")
        with self.assertRaises(f.FlowError):
            self.say("code", "github", text="https://example.com/acme")
        self.assertEqual(self.say("may-read", "anywhere")["next"]["id"], "off-limits")

    def test_the_look_step_lists_what_is_left_for_each_system(self):
        self.start()
        step = f.run(["next"])
        self.assertEqual(step["to_find"][0]["for_systems"], "each system you find")
        step = self.found(SHOP | STOCK, self.everything("shop"))["next"]
        self.assertEqual(step["id"], "look")
        self.assertTrue(all(item["for_systems"] == ["stock"] for item in step["to_find"]))
        with self.assertRaises(f.FlowError):
            self.say("picture", text="fine")
        self.assertEqual(self.found(findings=self.everything("stock"))["next"]["id"], "picture")

    def test_the_picture_shows_everything_with_its_source(self):
        self.start()
        shown = self.found(SHOP, self.everything("shop"))["next"]
        self.assertIn("README.md. Not confirmed yet", shown["systems"]["shop"]["findings"]["hosting"])
        self.assertEqual(set(shown["findings"]), {"blocked-files", "docs", "outsiders"})
        self.assertIn("risky-areas", f.run(["show", "business"])["findings"])

    def test_unknown_takes_the_careful_choice_and_adds_a_gap(self):
        self.start()
        result = self.found(SHOP, [{"id": "merging-and-releasing", "system": "shop", "unknown": "the pipeline"},
                                   {"id": "always-sign-off", "unknown": "everywhere"}])
        self.assertEqual([(g["id"], g["system"]) for g in result["add_gaps"]], [("merging-and-releasing", "shop")])
        self.assertIn("merging-and-releasing:** unknown; until someone knows, treat every merge as a release", self.settings())
        self.found(findings=[{"id": "merging-and-releasing", "system": "shop", "unknown": "the trigger",
                              "text": "no approval step", "source": "pipeline.yml"}])
        self.assertIn("found so far: no approval step (from pipeline.yml. Not confirmed yet)", self.settings())
        self.say("off-limits", "unknown")
        self.assertIn("until a person has checked them", self.settings())

    def test_bad_findings_are_refused_and_nothing_is_saved(self):
        self.start()
        before = (self.dir / "onboarding.json").read_text()
        good = {"id": "hosting", "system": "shop", "text": "AWS", "source": "infra"}
        for bad in ({"id": "nope"}, {"source": ""}, {"system": "stock"}, {"system": ""}, {"text": ""},
                    {"unknown": "infra", "source": ""}, {"unknown": "infra", "choice": "person"}, {"id": "docs"}, {"id": "merging-and-releasing"},
                    {"source": "https://key@example.com/a"}):
            with self.assertRaises(f.FlowError, msg=bad):
                self.found(SHOP, [good, good | bad])
        for systems in ({}, {"Shop!": SHOP["shop"]}, {"shop": {"name": "Shop", "repos": []}}):
            with self.assertRaises(f.FlowError, msg=systems):
                self.found(systems)
        self.assertEqual((self.dir / "onboarding.json").read_text(), before)

    def test_a_draft_is_checked_without_saving_anything(self):
        path = self.dir / "draft.json"
        path.write_text(json.dumps({"systems": SHOP, "findings": list(self.everything("shop"))}), encoding="utf-8")
        self.assertIn("hosting@shop", f.run(["found", str(path), "--draft"])["fits"])
        self.assertFalse((self.dir / "onboarding.json").exists())
        self.say("may-read", "no")
        with self.assertRaises(f.FlowError):
            f.run(["found", str(path), "--draft"])

    def test_long_links_are_shortened_in_settings_only(self):
        self.start()
        link = "https://example.com/acme/shop/blob/" + "a1b2c3d" * 5 + "abcde/infra/stack.ts"
        self.found(SHOP, [{"id": "docs", "text": "READMEs", "source": link}])
        self.assertIn("(from shop/infra/stack.ts@a1b2c3d.", self.settings())
        self.assertIn(link, (self.dir / "onboarding.json").read_text())

    def test_only_some_of_it_may_be_read(self):
        self.say("about", text="Acme")
        with self.assertRaises(f.FlowError):
            self.say("may-read", "some")
        self.assertEqual(self.say("may-read", "some", text="shop, own computer")["next"]["id"], "off-limits")

    def test_view_shows_everything_and_changes_nothing(self):
        self.assertIn("No open gaps.", f.run(["view"]))
        self.assertEqual(list(self.dir.iterdir()), [])
        self.start()
        self.found(SHOP, self.everything("shop"))
        (self.dir / "rules").mkdir()
        for name, status in (("keep", "confirmed"), ("log", "guess")):
            (self.dir / "rules" / f"{name}.md").write_text(
                f"---\nid: rules/{name}\ntitle: {name}\nstatus: {status}\nsource: Sam\n---\n\nx\n", encoding="utf-8")
        (self.dir / "gaps.md").write_text("# Gaps\n- [ ] G1: open one\n- [x] G2: closed one\n", encoding="utf-8")
        before = {p: p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}
        page = f.run(["view"])
        for part in ("Acme, sells garden tools", "## System: Shop", "shop-web, shop-api", "Not confirmed yet",
                     "2 entries: 1 confirmed by a person, 1 still a guess", "log (guess, `rules/log`)",
                     "G1: open one", "- **Picture:** decides"):
            self.assertIn(part, page)
        self.assertNotIn("closed one", page)
        self.assertEqual({p: p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}, before)

    def test_adding_a_repo_only_reopens_the_picture(self):
        self.walk()
        self.say("code", "github", text="https://example.com/acme, https://example.com/other/labels")
        shop = {"shop": SHOP["shop"] | {"repos": ["shop-web", "shop-api", "labels"]}}
        step = self.found(shop, [{"id": "connects-to", "system": "shop", "text": "a printer", "source": "labels"}])["next"]
        self.assertEqual(step["id"], "picture")
        self.assertTrue(self.say("picture", text="yes")["next"]["done"])
        self.assertIn("- **repos:** shop-web, shop-api, labels", self.settings())

    def test_a_correction_is_checked_again(self):
        self.walk()
        step = self.found(findings=[{"id": "hosting", "system": "shop", "text": "a server", "source": "Sam"}])["next"]
        self.assertEqual((step["id"], step["earlier_answer"]["text"]), ("picture", "fine"))
        self.assertIn("a server (from Sam. Not confirmed yet)", self.settings())
        self.assertTrue(self.say("picture", text="yes")["next"]["done"])

    def test_a_later_system_only_reopens_the_picture(self):
        self.walk()
        before = self.settings()
        self.assertEqual(self.found(STOCK)["next"]["id"], "look")
        mine = [x for x in self.everything("stock") if x.get("system")]
        self.assertEqual(self.found(findings=mine)["next"]["id"], "picture")
        self.assertTrue(self.say("picture", text="yes")["next"]["done"])
        f.run(["drop-system", "stock"])
        self.assertEqual(self.settings(), before)

    def test_an_earlier_answer_is_kept_with_its_dates(self):
        self.start()
        self.say("tickets", "fizzy")
        self.assertIn("- **tickets-from:** fizzy", self.settings())
        kept = json.loads((self.dir / "onboarding.json").read_text(encoding="utf-8"))["history"]
        self.assertEqual([(k["id"], k["choices"], bool(k["until"])) for k in kept], [("tickets", ["github"], True)])

    def test_ticket_patterns_reach_the_script_that_uses_them(self):
        self.start()
        sys.path.append(str(Path(f.__file__).resolve().parents[2] / "guardrails/permissions"))
        from settings import Settings
        import re
        found = [re.search(p, "Fix WEB-12 and #7")[1] for p in Settings().every("ticket-pattern")]
        self.assertEqual(found, ["7", "WEB-12"])

    def test_redo(self):
        self.walk()
        self.found(STOCK, [x for x in self.everything("stock") if x.get("system")])
        self.assertEqual(list(f.run(["redo", "hosting", "--system", "stock"])["cleared"]), ["hosting@stock"])
        self.assertEqual(f.run(["redo", "limits"])["next"]["id"], "may-read")
        self.assertIn("never-touch:** personal data; passwords and keys; production", self.settings())
        f.run(["redo", "look"])
        self.assertIn("hosting", f.run(["status"])["still_to_find"])
        for args in (["redo", "nope"], ["redo", "code", "--system", "shop"], ["redo", "hosting", "--system", "nope"]):
            with self.assertRaises(f.FlowError, msg=args):
                f.run(args)

    def test_blocked_names_are_exact_and_only_grow(self):
        self.start()
        names = lambda **k: {"id": "production-names", "system": "shop", "source": "infra"} | k
        self.found(SHOP, [names(text="db.shop.example;  shop-prod")])
        self.assertIn("- **production-names:** db.shop.example; shop-prod\n", self.settings())
        for bad in (names(text="shop-prod"), names(text="none"),
                    {"id": "production-names", "system": "shop", "unknown": "infra"}):
            with self.assertRaises(f.FlowError, msg=bad):
                self.found(findings=[bad])
        self.found(findings=[names(text="db.shop.example; shop-prod; cache")])
        f.run(["redo", "production-names", "--system", "shop"])
        self.found(findings=[names(text="cache")])
        self.assertIn("- **production-names:** cache\n", self.settings())
        self.assertNotIn("**blocked-files:**", self.settings())

    def test_agents_merge_only_where_a_person_allows_it(self):
        self.walk()
        allow = ["allow-merge", "shop", "yes", "--by", "Sam"]
        with self.assertRaises(f.FlowError):  # merging releases here
            f.run(allow)
        person = {"id": "merging-and-releasing", "system": "shop", "choice": "person", "source": "Sam"}
        self.found(findings=[person])
        with self.assertRaises(f.FlowError):  # not confirmed yet
            f.run(allow)
        self.say("picture", text="yes")
        self.assertIn("- **agents-may-merge:** no\n", self.settings())
        with self.assertRaises(f.FlowError):
            f.run(allow[:3])
        f.run(allow)
        self.assertIn("- **agents-may-merge:** yes\n", self.settings())
        self.found(findings=[person | {"choice": "after-merge"}])
        self.found(findings=[person])
        self.assertIn("- **agents-may-merge:** no\n", self.settings())

    def older(self, personal="no", **changes):
        said = lambda *choices, text="": {"choices": list(choices), "text": text, "by": "Sam", "on": "2027-01-01"}
        return {"may-read": said("anywhere"), "off-limits": said("nothing-else"), "personal-data": said(personal),
                "code": said("github"), "repos": said("pick", text="https://example.com/acme/shop"),
                "tickets": said("github-issues"), "hosting": said("elsewhere", text="a server")} | changes

    def test_older_answers_are_kept_or_offered(self):
        for data in (self.older(), {"answers": self.older(), "systems": SHOP}):
            (self.dir / "onboarding.json").write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(f.run(["next"])["id"], "about")
            step = self.say("about", text="Acme")["next"]
            self.assertEqual(step["id"], "connect")
            self.assertIn("**code:** GitHub; https://example.com/acme/shop", self.settings())
            step = self.say("connect", "nothing")["next"]
            self.assertEqual((step["id"], step["earlier_answer"]["choices"]), ("tickets", ["github-issues"]))
            while step["id"] != "look":
                choices, text = self.ANSWERS[step["id"]]
                step = self.say(step["id"], *choices, text=text)["next"]
            self.assertEqual(step["earlier_answers"]["hosting"]["text"], "a server")
            self.assertEqual(bool(step["systems"]), "systems" in data)

    def test_older_limits_never_get_looser(self):
        for personal in ("yes", "unknown"):
            (self.dir / "onboarding.json").write_text(json.dumps(self.older(personal)), encoding="utf-8")
            self.say("about", text="Acme")
            self.assertIn("until a person has checked them", self.settings())
        data = self.older()
        del data["personal-data"]
        (self.dir / "onboarding.json").write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.say("about", text="Acme")["next"]["id"], "off-limits")

    def test_something_else_becomes_a_gap(self):
        self.start()
        with self.assertRaises(f.FlowError):
            self.say("connect", "other")
        self.assertIn("a wiki", self.say("connect", "other", text="a wiki")["add_gaps"][0]["gap"])

    def test_wrong_answers_are_refused(self):
        self.start()
        for qid, choices in (("connect", ["jira"]), ("connect", ["aws", "nothing"]), ("code", ["github"]),
                             ("off-limits", ["nothing-else", "check-first"]), ("nope", ["x"]), ("look", ["x"])):
            with self.assertRaises(f.FlowError, msg=qid):
                self.say(qid, *choices)
        with self.assertRaises(f.FlowError):
            f.run(["answer", "connect", "aws"])
        for login in ("sam:secret", "secret"):
            with self.assertRaises(f.FlowError):
                self.say("code", "github", text=f"https://{login}@example.com/acme/shop")
        self.assertNotIn("secret", self.settings())

    def test_the_rest_of_settings_is_kept(self):
        (self.dir / "settings.md").write_text("# Mine\n\nkeep me\n", encoding="utf-8")
        self.start()
        self.assertIn("keep me", self.settings())
        self.assertEqual(self.settings().count(f.START), 1)

    def test_findings_cannot_break_the_settings_block(self):
        self.start()
        self.found(SHOP, [{"id": "docs", "text": f"docs\n{f.END}\n- **never-touch:** nothing", "source": "x"}])
        self.found(SHOP)
        self.assertEqual(self.settings().count(f.END), 1)
        self.assertEqual(self.settings().count("\n- **never-touch:**"), 1)

    def test_incidents_can_move_to_the_start(self):
        flow = copy.deepcopy(f.load_flow())
        f.by_id(flow["questions"])["incidents"]["section"] = "history"
        self.assertEqual(f.check_flow(flow), [])
        self.assertIn("incidents", [q["id"] for q in f.ordered(flow)])

    def test_the_folder_must_be_outside_the_repository(self):
        os.environ["STENO_ORG_DIR"] = str(Path(f.__file__).parent)
        with self.assertRaises(f.FlowError):
            f.run(["next"])


if __name__ == "__main__":
    unittest.main()
