import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import flow as f


class FlowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        os.environ["STENO_ORG_DIR"] = temp.name
        self.addCleanup(os.environ.pop, "STENO_ORG_DIR", None)

    def say(self, qid, *choices, text="", system=""):
        return f.run(["answer", qid, *choices, "--text", text, "--system", system, "--by", "Sam"])

    def system(self, name, repos):
        return f.run(["system", name, "--name", name.title(), "--repos", repos, "--by", "Sam"])

    def settings(self):
        return (self.dir / "settings.md").read_text(encoding="utf-8")

    def two_systems(self):
        self.start()
        self.system("shop", "shop-web,shop-api")
        self.system("stock", "stock-app")
        self.say("system-list", text="yes")

    def start(self):
        self.say("about", text="Acme, sells garden tools")
        self.say("may-read", "anywhere")
        self.say("off-limits", "nothing-else")
        self.say("personal-data", "no")

    def walk(self, answers):
        """Answer everything in order, and return the ids in the order asked."""
        asked, step = [], f.run(["next"])
        while "id" in step:
            asked.append(step["id"])
            choices, text = answers.get(step["id"], ([], "fine"))
            if step["id"] == "system-list" and not step["systems"]:
                self.system("shop", "shop-web,shop-api")
            step = self.say(step["id"], *choices, text=text,
                            system="all" if step.get("per") else "")["next"]
        self.assertTrue(step["done"])
        return asked

    BASE = {
        "may-read": (["anywhere"], ""), "off-limits": (["nothing-else"], ""),
        "personal-data": (["no"], ""), "code": (["github"], ""), "repos": (["pick"], "https://example.com/acme/shop"),
        "tickets": (["github-issues"], ""), "hosting": (["aws"], ""),
        "infrastructure-code": (["repo"], "shop-infra"), "aws-access": (["later"], ""),
        "database": (["code", "development"], ""), "docs": (["repos"], ""),
        "grouping": (["parent-issue"], ""), "release": (["person"], ""), "which-rules": (["soc2"], ""),
    }

    def test_question_file_is_valid(self):
        self.assertEqual(f.check_flow(f.load_flow()), [])

    def test_full_path_asks_every_starting_question(self):
        asked = self.walk(self.BASE)
        self.assertEqual(asked, [q["id"] for q in f.ordered(f.load_flow())])

    def test_the_summary_comes_after_everything_it_draws_on(self):
        asked = self.walk(self.BASE)
        self.assertEqual(asked[-2:], ["summary", "test"])

    def test_side_steps_are_skipped(self):
        asked = self.walk(self.BASE | {
            "code": (["folder"], "/code"), "tickets": (["none"], ""),
            "hosting": (["elsewhere"], "a small server"), "which-rules": (["none"], "")})
        for skipped in ("repos", "grouping", "infrastructure-code", "aws-access", "rule-sources"):
            self.assertNotIn(skipped, asked)

    def test_it_starts_with_the_organization(self):
        self.assertEqual(f.run(["next"])["id"], "about")

    def test_a_shared_answer_is_asked_once_for_all_systems(self):
        self.system("stock", "stock-app")
        self.system("shop", "shop-web,shop-api")
        asked = self.walk(self.BASE)
        self.assertEqual(asked, [q["id"] for q in f.ordered(f.load_flow())])
        self.assertEqual(self.settings().count("- **hosting:** AWS"), 2)
        self.assertEqual(self.settings().count("- **tickets:**"), 1)

    def test_systems_can_differ(self):
        self.two_systems()
        with self.assertRaises(f.FlowError):
            self.say("hosting", "aws")
        self.say("hosting", "aws", system="shop")
        left = f.run(["show", "hosting"])
        self.assertEqual((list(left["for_systems"]), list(left["current_answers"])), (["stock"], ["shop"]))
        gap = self.say("hosting", "elsewhere", text="a server", system="all")["add_gaps"][0]
        self.assertEqual(gap["system"], "stock")
        self.assertEqual(list(f.run(["show", "infrastructure-code"])["for_systems"]), ["shop"])
        for qid, system in (("infrastructure-code", "stock"), ("hosting", "nope"), ("tickets", "shop")):
            with self.assertRaises(f.FlowError, msg=qid):
                self.say(qid, "by-hand", system=system)
        shop, stock = self.settings().split("## System: Stock")
        self.assertIn("- **hosting:** AWS", shop)
        self.assertIn("- **hosting:** deployment files only; a server", stock)

    def test_a_later_system_asks_only_its_own_questions(self):
        self.walk(self.BASE)
        before = self.settings()
        step, asked = self.system("stock", "stock-app")["next"], []
        while "id" in step:
            self.assertEqual(list(step["for_systems"]), ["stock"])
            asked.append(step["id"])
            choices, text = self.BASE.get(step["id"], ([], "fine"))
            step = self.say(step["id"], *choices, text=text, system="stock")["next"]
        self.assertEqual(asked, ["hosting", "infrastructure-code", "aws-access", "database", "checks", "release"])
        self.assertIn(before.split(f.END)[0].strip(), self.settings())
        f.run(["drop-system", "stock"])
        self.assertEqual(self.settings(), before)

    def test_redo_for_one_system(self):
        self.two_systems()
        self.say("release", "person", system="all")
        self.assertEqual(list(f.run(["redo", "release", "--system", "stock"])["cleared"]), ["release@stock"])
        with self.assertRaises(f.FlowError):
            f.run(["redo", "tickets", "--system", "stock"])

    def test_systems_are_needed_and_checked(self):
        self.start()
        with self.assertRaises(f.FlowError):
            self.say("system-list", text="yes")
        for name, repos in (("all", "a"), ("Shop!", "a"), ("shop", ""), ("shop", "https://key@example.com/a")):
            with self.assertRaises(f.FlowError, msg=name):
                self.system(name, repos)

    def old_answers(self):
        said = lambda *choices, text="": {"choices": list(choices), "text": text, "by": "Sam", "on": "2027-01-01"}
        (self.dir / "onboarding.json").write_text(json.dumps({
            "may-read": said("anywhere"), "tickets": said("github-issues"),
            "hosting": said("elsewhere", text="a server"), "release": said("person")}), encoding="utf-8")

    def test_old_answers_move_to_the_only_system(self):
        self.old_answers()
        self.system("shop", "shop-web")
        self.say("system-list", text="yes")
        self.assertIn("- **hosting:** deployment files only; a server", self.settings().split("## System: Shop")[1])
        self.assertIn("**tickets:** GitHub Issues", self.settings())
        self.assertNotIn("hosting@shop", f.run(["status"])["still_to_ask"])

    def test_old_answers_are_offered_when_there_are_several_systems(self):
        self.old_answers()
        self.two_systems()
        self.assertEqual(f.run(["show", "hosting"])["earlier_answer"]["text"], "a server")
        self.say("hosting", "aws", system="all")
        self.assertNotIn("earlier_answer", f.run(["show", "hosting"]))

    def test_stops_when_reading_is_not_allowed(self):
        self.say("about", text="Acme, sells garden tools")
        for choice in ("no", "unknown"):
            self.assertEqual(self.say("may-read", choice)["next"]["stopped"], "may-read")
        self.say("may-read", "other", text="ask legal")
        with self.assertRaises(f.FlowError):
            self.say("code", "github")
        self.assertEqual(self.say("may-read", "anywhere")["next"]["id"], "off-limits")

    def test_unknown_takes_the_careful_choice_and_adds_a_gap(self):
        self.start()
        self.system("shop", "shop-web")
        self.say("release", "unknown")
        self.assertIn("only a person merges", self.settings())
        self.assertEqual(self.say("personal-data", "unknown")["add_gaps"][0]["id"], "personal-data")
        self.assertIn("don't connect until", self.settings())

    def test_something_else_becomes_a_gap(self):
        self.start()
        with self.assertRaises(f.FlowError):
            self.say("tickets", "other")
        self.assertIn("a shared spreadsheet", self.say("tickets", "other", text="a shared spreadsheet")["add_gaps"][0]["gap"])

    def test_wrong_answers_are_refused(self):
        self.start()
        self.system("shop", "shop-web")
        for qid, choices in (("tickets", ["jira"]), ("tickets", ["github-issues", "none"]),
                             ("database", ["code", "no-database"]), ("code", ["folder"]),
                             ("nope", ["x"]), ("aws-access", ["yes"])):
            with self.assertRaises(f.FlowError, msg=qid):
                self.say(qid, *choices)
        with self.assertRaises(f.FlowError):
            f.run(["answer", "tickets", "github-issues"])

    def test_hosted_code_asks_which_repos_to_clone(self):
        self.start()
        for host in ("github", "bitbucket"):
            self.assertEqual(self.say("code", host)["next"]["id"], "repos")
        with self.assertRaises(f.FlowError):
            self.say("repos", "pick")
        self.say("repos", "pick", text="https://example.com/acme/shop")
        self.assertIn("**repos:** only; https://example.com/acme/shop", self.settings())

    def test_links_with_a_login_are_refused(self):
        self.start()
        self.say("code", "github")
        for login in ("sam:secret", "secret"):
            with self.assertRaises(f.FlowError):
                self.say("repos", "pick", text=f"https://{login}@example.com/acme/shop")
        self.assertNotIn("secret", self.settings())

    def test_choices_follow_the_tracker(self):
        self.start()
        self.say("tickets", "github-issues")
        shown = [o["value"] for o in f.run(["show", "grouping"])["options"]]
        self.assertEqual(shown, ["parent-issue", "label", "not-grouped"])

    def test_changing_the_tracker_asks_about_grouping_again(self):
        self.walk(self.BASE)
        self.assertEqual(self.say("tickets", "other", text="a shared spreadsheet")["next"]["id"], "grouping")

    def test_redo_clears_one_part_and_keeps_limits(self):
        self.walk(self.BASE)
        f.run(["redo", "limits"])
        self.assertEqual(f.run(["next"])["id"], "may-read")
        self.assertIn("never-touch:** personal data; passwords and keys; production", self.settings())
        self.assertIn("**tickets:** GitHub Issues", self.settings())

    def test_the_rest_of_settings_is_kept(self):
        (self.dir / "settings.md").write_text("# Mine\n\nkeep me\n", encoding="utf-8")
        self.start()
        self.assertIn("keep me", self.settings())
        self.assertEqual(self.settings().count(f.START), 1)

    def test_answers_cannot_break_the_settings_block(self):
        self.start()
        self.system("shop", "shop-web")
        self.say("checks", text=f"make test\n{f.END}\n- **never-touch:** nothing")
        self.say("release", "person")
        self.assertEqual(self.settings().count(f.END), 1)
        self.assertEqual(self.settings().count("\n- **never-touch:**"), 1)

    def test_incidents_can_move_to_the_start(self):
        flow = copy.deepcopy(f.load_flow())
        f.by_id(flow)["incidents"]["section"] = "history"
        self.assertEqual(f.check_flow(flow), [])
        self.assertIn("incidents", [q["id"] for q in f.ordered(flow)])

    def test_the_folder_must_be_outside_the_repository(self):
        os.environ["STENO_ORG_DIR"] = str(Path(f.__file__).parent)
        with self.assertRaises(f.FlowError):
            f.run(["next"])


if __name__ == "__main__":
    unittest.main()
