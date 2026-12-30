"""Run with: python3 -m unittest discover plugin/guardrails/phases"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phases  # noqa: E402
from phases import BUILT, NAMES, Database, PhaseError  # noqa: E402

ONE, TWO = {"shop": "aaa"}, {"shop": "bbb"}
CHECK = {"name": "tests", "outcome": "passed", "proof": "tests.log"}


def content(phase):
    said = {need: f"Something about {need}." for need in BUILT[NAMES.index(phase)].needs}
    return {**said, **({"checks": [CHECK]} if phase == "Test" else {"rating": "low"} if phase in ("Plan", "Classify") else {})}


class PhasesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Database(Path(temp.name) / "steno.db")
        self.addCleanup(self.db.close)
        self.change = phases.start(self.db, "Fix the label", {"shop": "fix/label"})

    def save(self, phase, commits=ONE, **more):
        by = more.pop("by", BUILT[NAMES.index(phase)].by)
        return phases.save(self.db, self.change, phase, by, {**content(phase), **more.pop("content", {})}, commits, **more)

    def up_to(self, last, commits=ONE):
        for name in NAMES[:NAMES.index(last) + 1]:
            now = self.save(name, commits)
        return now

    def now(self, commits=ONE):
        return phases.current(self.db, self.change, commits)

    def refused(self, words, *args, **more):
        with self.assertRaisesRegex(PhaseError, words):
            self.save(*args, **more)

    def test_a_change_goes_through_every_phase_in_order(self):
        self.assertEqual(self.now(), "Request")
        for name, following in zip(NAMES[:8], [*NAMES[1:8], None]):
            self.assertEqual(self.save(name), following)
        self.assertEqual([where for _, where in phases.overview(self.db, self.change, ONE)], ["done"] * 8 + ["to do, not built yet"] * 2)

    def test_no_phase_can_be_skipped(self):
        for place, name in enumerate(NAMES[:8]):
            for later in NAMES[place + 1:8]:
                self.refused(f"{later} can't start yet: {name}", later)
            self.save(name)

    def test_a_new_commit_needs_new_proof_from_build_on(self):
        self.up_to("Classify")
        self.assertEqual(phases.missing(self.db, self.change, ONE), [])
        self.assertEqual(phases.missing(self.db, self.change, TWO), ["Build", "Test", "Review", "Classify"])
        self.refused("Build has no proof", "Review", TWO)

    def test_a_failure_goes_back_to_build(self):
        for name in ("Test", "Review", "Hand over"):
            with self.subTest(name):
                self.up_to(NAMES[NAMES.index(name) - 1])
                self.assertEqual(self.save(name, result="failed"), "Build")
                self.refused("Build has no proof", name)

    def test_a_fix_after_a_failure_can_pass(self):
        self.up_to("Test")
        self.save("Review", result="failed")
        for name in NAMES[3:8]:
            now = self.save(name, TWO)
        self.assertIsNone(now)

    def test_a_new_plan_undoes_what_came_after(self):
        self.up_to("Review")
        self.assertEqual(self.save("Plan"), "Build")

    def test_proof_comes_from_the_right_one(self):
        self.up_to("Understand")
        self.refused("comes from the person", "Plan", by="builder")
        self.save("Plan"), self.save("Build"), self.save("Test")
        self.refused("comes from the reviewer", "Review", by="builder")

    def test_proof_must_be_complete(self):
        self.up_to("Test")
        self.refused("nothing about privacy", "Review", content={"privacy": " "})
        self.refused("unknown parts: mood", "Review", content={"mood": "good"})
        self.save("Review")
        self.refused("rating is one of", "Classify", content={"rating": "fine"})

    def test_checks_that_could_not_run_are_shown(self):
        self.up_to("Build")
        skipped = {"name": "scan", "outcome": "could not run", "proof": "no scanner installed"}
        self.refused("none that ran", "Test", content={"checks": [skipped]})
        self.refused("failed check", "Test", content={"checks": [CHECK, {**CHECK, "outcome": "failed"}]})
        self.refused("why it couldn't run", "Test", content={"checks": [CHECK, {**skipped, "proof": ""}]})
        self.assertEqual(self.save("Test", content={"checks": [CHECK, skipped]}), "Review")

    def test_only_test_review_and_hand_over_can_fail(self):
        self.refused("can't be saved as 'failed'", "Request", result="failed")

    def test_release_and_monitor_are_not_built(self):
        self.up_to("Hand over")
        with self.assertRaisesRegex(PhaseError, "isn't built yet"):
            phases.save(self.db, self.change, "Release", "", {}, ONE)

    def test_every_repository_counts(self):
        both = phases.start(self.db, "Two places", {"shop": "feature/b", "api": "feature/b"})
        with self.assertRaisesRegex(PhaseError, "api, shop"):
            phases.current(self.db, both, ONE)
        self.assertEqual(phases.current(self.db, both, {"shop": "a", "api": "b"}), "Request")

    def test_a_branch_belongs_to_one_change(self):
        with self.assertRaisesRegex(PhaseError, "already belongs"):
            phases.start(self.db, "Another", {"shop": "fix/label"})


if __name__ == "__main__":
    unittest.main()
