"""Run with: python3 -m unittest discover plugin/guardrails/classification"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "context-layer/database")]
import decide  # noqa: E402
import facts  # noqa: E402
from database import Database  # noqa: E402

NO = {name: {"answer": "no", "why": "Looked at every caller."} for name in decide.load()["ask"]}


class ClassificationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "shop"
        self.db = Database(Path(temp.name) / "steno.db")
        self.addCleanup(self.db.close)
        with self.db.writing() as link:
            link.execute("INSERT INTO areas (name, worst, confirmed_by) VALUES ('Pages', 'Someone sees a wrong price', 'Sam')")
            link.executemany("INSERT INTO area_files VALUES ('Pages', 'acme/shop', ?)", [("lib/",), ("package.json",)])
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.repo)], check=True)
        self.start = self.commit({"lib/page.py": "x = 1  # one\n", "lib/page.js": "let a = 1;\n", "tests/test_page.py": "assert 1\nassert 2\n",
                                  "package.json": '{\n  "dependencies": {\n    "left": "1.0.0"\n  }\n}\n'})

    def commit(self, files):
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8") if text is not None else path.unlink()
        for args in (["add", "-A"], ["-c", "user.name=a", "-c", "user.email=a@b.example", "commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(self.repo), *args], check=True)
        return facts.git(self.repo, "rev-parse", "HEAD").strip()

    def look(self, files, listed=()):
        tip = self.commit(files)
        return facts.collect(self.db, "acme/shop", self.repo, self.start, tip, listed)

    def kinds(self, files, **more):
        return {kind for entry in self.look(files, **more) for kind in entry["kinds"]}

    def reset(self):
        subprocess.run(["git", "-C", str(self.repo), "reset", "-q", "--hard", self.start], check=True)

    def test_what_a_script_can_see(self):
        for files, expected in (
                ({"lib/page.py": "x  =  1\n\n# a comment\n"}, {"formatting"}),
                ({"lib/page.py": "x = 2  # one\n"}, set()),
                ({"lib/page.js": "let a  = 1;\n"}, set()),  # Can't be proven, so it isn't claimed.
                ({"tests/test_page.py": "assert 1\nassert 2\nassert 3\n"}, {"added tests"}),
                ({"tests/test_page.py": "assert 1\n"}, {"removed test"}),
                ({"tests/test_page.py": None}, {"removed test"}),
                ({"docs/how.md": "hello"}, {"documentation"}),
                ({"lib/prompt.md": "You are..."}, set()),
                ({"lib/user_auth/login.js": "x"}, {"access"}),
                ({"priv/repo/migrations/1_add.exs": "x"}, {"database"}),
                ({"lib/page.js": "db.run('ALTER TABLE users ADD x')\n"}, {"database"}),
                ({"lib/user.ex": '  schema "users" do\n    field :email, :string\n'}, {"database"}),
                ({"lib/User.java": "  @Column(name = \"email\")\n"}, {"database"}),
                ({"Dockerfile": "FROM x"}, {"infrastructure"}),
                ({"package.json": '{\n  "dependencies": {\n    "left": "2.0.0"\n  }\n}\n'}, {"library update"}),
                ({"package.json": '{\n  "dependencies": {\n    "left": "1.0.0",\n    "right": "1.0.0"\n  }\n}\n'}, {"new library"}),
                ({"lib/page.js": "let a = 1;\nconsole.log(user)\n"}, {"logging"}),
                ({"lib/author.js": "x", "lib/oracle.js": "x", "lib/página.js": "x"}, set()),
                ({"lib/authorize.js": "x"}, {"access"})):
            with self.subTest(files):
                self.assertEqual(self.kinds(files), expected)
                self.reset()

    def test_the_organizations_list_wins(self):
        self.assertEqual(self.kinds({"tests/test_new.py": "assert 1"}, listed=["tests/"]), {"listed file"})

    def test_an_ordinary_change_depends_on_the_answers(self):
        found = self.look({"lib/page.js": "let a = 2;\n"})
        result = decide.decide(found, NO)
        self.assertEqual((result["rating"], result["could_merge_alone"]), ("low", False))
        for name, expected in (("worst outcome", "high"), ("users notice", "medium"), ("untested", "medium")):
            for answer in ("yes", "unsure"):
                said = {**NO, name: {"answer": answer, "why": "Prices could be wrong."}}
                self.assertEqual(decide.decide(found, said)["rating"], expected)

    def test_answers_need_a_reason(self):
        found = self.look({"lib/page.js": "let a = 2;\n"})
        for said in ({}, {**NO, "untested": {"answer": "no", "why": "fine"}}, {**NO, "untested": {"answer": "maybe", "why": "a b c"}}):
            with self.assertRaises(decide.RuleError):
                decide.decide(found, said)

    def test_only_a_change_that_is_all_safe_could_merge_alone(self):
        safe = {"docs/how.md": "hello", "tests/test_new.py": "assert 1"}
        result = decide.decide(self.look(safe), {})
        self.assertEqual((result["rating"], result["could_merge_alone"], result["extra_testing"]), ("low", True, False))
        self.assertFalse(decide.decide(self.look({"lib/page.js": "let a = 3;\n"}), NO)["could_merge_alone"])

    def test_a_danger_is_high_whatever_the_answers(self):
        result = decide.decide(self.look({"lib/login.js": "x"}), NO)
        self.assertEqual((result["rating"], result["extra_testing"], result["reasons"][0]["files"]), ("high", True, ["lib/login.js"]))

    def test_an_unknown_area_or_a_past_incident_is_at_least_medium(self):
        self.assertEqual(decide.decide(self.look({"other/new.js": "x"}), NO)["reasons"][0]["rule"], "unknown area")
        self.reset()
        with self.db.writing() as link:
            link.execute("UPDATE areas SET confirmed_by = ''")
        self.assertEqual(decide.decide(self.look({"lib/page.js": "let a = 2;\n"}), NO)["reasons"][0]["rule"], "unknown area")
        self.reset()
        with self.db.writing() as link:
            link.execute("UPDATE areas SET confirmed_by = 'Sam'")
            link.execute("INSERT INTO incidents (title, area) VALUES ('Prices were blank', 'Pages')")
        result = decide.decide(self.look({"lib/page.js": "let a = 2;\n"}), NO)
        self.assertEqual((result["rating"], result["extra_testing"], result["reasons"][0]["detail"]), ("medium", True, "Pages: Prices were blank"))

    def test_a_rating_only_goes_up(self):
        result = decide.decide(self.look({"lib/page.js": "let a = 2;\n"}), NO, floor="high")
        self.assertEqual((result["rating"], result["reasons"][0]["rule"]), ("high", "first rating"))

    def test_a_plan_gets_a_first_rating_from_its_files(self):
        plan = facts.planned(self.db, "acme/shop", ["lib/page.js"])
        self.assertEqual(decide.decide(plan)["rating"], "low")
        self.assertEqual(decide.decide(facts.planned(self.db, "acme/shop", ["lib/session.js"]))["rating"], "high")

    def test_broken_rules_are_refused(self):
        for text in ("danger  access  high", "danger  access  severe  -  why", "danger  a  high  -  x\ndanger  a  low  -  y"):
            with self.assertRaisesRegex(decide.RuleError, "can't be read"):
                decide.load(text)
        with self.assertRaisesRegex(decide.RuleError, "No rule"):
            decide.decide([{"file": "a", "kinds": ["strange"], "areas": []}])


if __name__ == "__main__":
    unittest.main()
