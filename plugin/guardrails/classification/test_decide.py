import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

import decide

HERE = pathlib.Path(__file__).parent
TEMPLATE = HERE.parent / "audit-trail" / "change-record.md"
SAFE_AREA = {"name": "help pages", "status": "confirmed", "source": "domain/help-pages",
             "harm": "limited", "notice": "quick", "fallback": True}


def change(part, **more):
    facts = {"commit": "abc", "parts": [part], "open_risks": 0,
             "impact": {"reach": "contained", "beyond_plan": False, "serious": []}}
    facts.update(more)
    return facts


def level(part, **more):
    return decide.judge(change(part, **more))["level"]


class Rules(unittest.TestCase):
    def test_proven_kind_is_low_even_in_a_risky_area(self):
        self.assertEqual("low", level({"kind": "comments-or-formatting", "proof": "same code",
                                       "area": {"name": "sign-in", "harm": "serious"}}))

    def test_kind_without_proof_is_not_low(self):
        self.assertEqual("deep", level({"kind": "refactor"}))

    def test_loosened_tests_are_deep_even_in_a_safe_area(self):
        self.assertEqual("deep", level({"kind": "tests-edited", "area": SAFE_AREA}))

    def test_confirmed_area_gets_a_quick_look(self):
        self.assertEqual("quick", level({"kind": "behavior", "area": SAFE_AREA}))

    def test_a_guess_never_lowers(self):
        for change_to in ({"status": "guess"}, {"source": ""}, {"fallback": None},
                          {"notice": "unknown"}, {"harm": "unknown"}):
            self.assertEqual("deep", level({"kind": "behavior", "area": {**SAFE_AREA, **change_to}}))

    def test_always_high_even_in_a_safe_area(self):
        for touch in decide.TOUCHES:
            self.assertEqual("deep", level({"touches": [touch], "area": SAFE_AREA}), touch)

    def test_checked_version_update_gets_a_quick_look(self):
        self.assertEqual("quick", level({"touches": ["version-update"], "update_checked": True}))

    def test_update_that_also_touches_the_database_stays_deep(self):
        self.assertEqual("deep", level({"touches": ["version-update", "database"], "update_checked": True}))

    def test_impact_raises_a_safe_area(self):
        part = {"kind": "behavior", "area": SAFE_AREA}
        for impact in ({}, {"reach": "wide", "beyond_plan": False},
                       {"reach": "contained", "beyond_plan": True},
                       {"reach": "contained", "beyond_plan": False, "serious": ["people can't sign up"]}):
            self.assertEqual("deep", level(part, impact=impact))

    def test_open_risk_never_merges_alone(self):
        part = {"kind": "tests-added", "proof": "only new tests"}
        self.assertEqual("quick", level(part, open_risks=1))
        self.assertEqual("quick", level(part, open_risks=None))

    def test_deepest_part_wins(self):
        facts = change({"kind": "tests-added", "proof": "only new tests"})
        facts["parts"].append({"touches": ["database"]})
        self.assertEqual("deep", decide.judge(facts)["level"])

    def test_unknown_or_missing_facts_are_deep(self):
        self.assertEqual("deep", level({"touches": ["something-new"], "area": SAFE_AREA}))
        self.assertEqual("deep", decide.judge({"commit": "abc"})["level"])


class Hiding(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.record = pathlib.Path(folder.name) / "2026-01-01-example.md"
        self.record.write_text(TEMPLATE.read_text())

    def run_it(self, *args, facts=""):
        return subprocess.run([sys.executable, str(HERE / "decide.py"), args[0], "--record",
                               str(self.record), *args[1:]], input=facts, capture_output=True, text=True)

    def suggest(self, facts=None):
        facts = facts or json.dumps(change({"touches": ["database"]}))
        return self.run_it("suggest", "--commit", "abc", facts=facts)

    def reveal(self, commit="abc", call="low"):
        return self.run_it("reveal", "--commit", commit, "--call", call, "--by", "Sam", "--why", "small")

    def test_stays_hidden_until_the_person_judges(self):
        out = self.suggest()
        self.assertEqual(0, out.returncode, out.stderr)
        self.assertNotIn("risk", out.stdout)
        saved = next(self.record.parent.glob(".*")).read_text()
        for given_away in ("deep", "database", "rule"):
            self.assertNotIn(given_away, saved)
        self.assertEqual(TEMPLATE.read_text(), self.record.read_text())
        self.assertIn("deep look", self.reveal().stdout)
        text = self.record.read_text()
        for expected in ("Own call, before", "can't be lowered", "The two disagree", "rule 2"):
            self.assertIn(expected, text)

    def test_cannot_judge_twice_or_reveal_without_a_suggestion(self):
        self.assertNotEqual(0, self.reveal().returncode)
        self.suggest()
        self.reveal()
        before = self.record.read_text()
        self.assertNotEqual(0, self.reveal(call="deep").returncode)
        self.assertNotEqual(0, self.suggest().returncode)
        self.assertEqual(before, self.record.read_text())

    def test_new_commit_needs_a_new_suggestion(self):
        self.suggest()
        self.assertNotEqual(0, self.reveal(commit="def").returncode)

    def test_a_fix_after_the_call_is_judged_again_and_keeps_the_first_call(self):
        self.suggest()
        self.reveal()
        fixed = json.dumps(change({"kind": "tests-added", "proof": "only new tests"}, commit="def"))
        self.assertEqual(0, self.run_it("suggest", "--commit", "def", facts=fixed).returncode)
        self.assertEqual(0, self.reveal(commit="def").returncode)
        text = self.record.read_text()
        first, second = text.split("## 7. ")[1].split("## 8. ")
        self.assertLess(first.index("`abc`"), first.index("`def`"))
        self.assertEqual(2, second.count("Own call, before"))
        self.assertIn("\n\n## Later events", second)

    def test_unreadable_facts_become_a_deep_look(self):
        result = self.suggest(facts="not json")
        self.assertEqual(0, result.returncode)
        self.assertIn("couldn't be read", result.stdout)
        self.assertNotIn("deep", result.stdout)
        self.assertIn("deep look", self.reveal().stdout)


if __name__ == "__main__":
    unittest.main()
