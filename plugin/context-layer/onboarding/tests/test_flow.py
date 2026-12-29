import copy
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

    def say(self, qid, *choices, text=""):
        return f.run(["answer", qid, *choices, "--text", text, "--by", "Sam"])

    def settings(self):
        return (self.dir / "settings.md").read_text(encoding="utf-8")

    def start(self):
        self.say("may-read", "anywhere")
        self.say("off-limits", "nothing-else")
        self.say("personal-data", "no")

    def walk(self, answers):
        """Answer everything in order, and return the ids in the order asked."""
        asked, step = [], f.run(["next"])
        while "id" in step:
            asked.append(step["id"])
            choices, text = answers.get(step["id"], ([], "fine"))
            step = self.say(step["id"], *choices, text=text)["next"]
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

    def test_side_steps_are_skipped(self):
        asked = self.walk(self.BASE | {
            "code": (["folder"], "/code"), "tickets": (["none"], ""),
            "hosting": (["elsewhere"], "a small server"), "which-rules": (["none"], "")})
        for skipped in ("repos", "grouping", "infrastructure-code", "aws-access", "rule-sources"):
            self.assertNotIn(skipped, asked)

    def test_stops_when_reading_is_not_allowed(self):
        for choice in ("no", "unknown"):
            self.assertEqual(self.say("may-read", choice)["next"]["stopped"], "may-read")
        self.say("may-read", "other", text="ask legal")
        with self.assertRaises(f.FlowError):
            self.say("code", "github")
        self.assertEqual(self.say("may-read", "anywhere")["next"]["id"], "off-limits")

    def test_unknown_takes_the_careful_choice_and_adds_a_gap(self):
        self.start()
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
