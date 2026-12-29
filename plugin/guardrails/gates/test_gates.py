"""Run with: python3 -m unittest discover plugin/guardrails/gates"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tools  # noqa: E402
from change import ALWAYS, Change  # noqa: E402
from store import StoreError  # noqa: E402

CHECK = HERE.parents[1] / "agentic-sdlc/change/run-check.sh"
CHECKER = "steno:checker"


class GatesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.org, self.repo = self.home / "org", self.home / "shop"
        self.org.mkdir()
        (self.org / "settings.md").write_text("- **risky-files:** auth/*; *.sql\n", encoding="utf-8")
        patch = mock.patch.dict(os.environ, {"STENO_ORG_DIR": str(self.org), "HOME": str(self.home)})
        patch.start()
        self.addCleanup(patch.stop)
        self.git("init", "-q", "-b", "main", str(self.repo), at=self.home)
        self.commit("a.js")
        self.git("checkout", "-q", "-b", "fix/label")

    def git(self, *args, at=None):
        subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b.example", *args], cwd=at or self.repo, check=True)

    def commit(self, name):
        (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / name).write_text(str(os.urandom(4)), encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", name)

    def tip(self):
        return Change.find(self.repo, "fix/label").tip()

    def agree(self, risk="simple", **more):
        return tools.agree(**{"title": "Fix the label", "request": "fix it", "goal": "A right label.", "done_when": "It reads Email",
                              "risk": risk, "why": "Only text.", "person": "once-over", "plan": "One line.\n## Not a section", "undo": "Revert it",
                              "repos": [str(self.repo)], "branch": "fix/label", **more})

    def check(self, result="passed", risk="simple", run=True, **more):
        start = tools.start_check(str(self.repo), "fix/label")
        if run:
            subprocess.run(["bash", CHECK, start["save_proof_in"], "tests", "--", "true"], cwd=self.repo,
                           check=True, stdout=subprocess.DEVNULL)
        return tools.finish_check(str(self.repo), "fix/label", self.tip(), result, "reworded label", risk, "Only text.", more.pop("person", "nothing"), "All fine.",
                                  **{**{part: "Not touched, text only." for part in ALWAYS}, "untested": "nothing", "confidence": "high", "confidence_why": "Its test ran.", **more})

    def guard(self, tool, given, agent="", cwd=None):
        call = {"tool_name": tool, "tool_input": given, "cwd": str(cwd or self.repo), "agent_type": agent}
        done = subprocess.run([sys.executable, HERE.parent / "permissions/guard.py"], input=json.dumps(call),
                              capture_output=True, text=True, check=True)
        out = json.loads(done.stdout)["hookSpecificOutput"] if done.stdout else {"permissionDecision": "pass"}
        self.reason = out.get("permissionDecisionReason", "")
        return out["permissionDecision"]

    def edit(self, name="a.js", **more):
        return self.guard("Edit", {"file_path": str(self.repo / name)}, **more)

    def run_(self, command, **more):
        return self.guard("Bash", {"command": command}, **more)

    def test_nothing_is_built_before_a_yes(self):
        self.assertEqual(self.edit(), "deny")
        for command in ("git commit -am x", "echo x > a.js", "cd .. && git -C shop commit -m x"):
            self.assertEqual(self.run_(command), "deny", command)
        for command in ("git status", "git checkout -b other", "node --test > /dev/null", "ls > ../notes.txt"):
            self.assertEqual(self.run_(command), "pass", command)
        self.agree()
        self.assertEqual((self.edit(), self.edit("new/deep/file.js"), self.run_("git commit -am x")), ("pass",) * 3)

    def test_a_yes_covers_one_branch_only(self):
        self.agree()
        self.git("checkout", "-q", "-b", "other")
        self.assertEqual(self.edit(), "deny")
        self.git("checkout", "-q", "main")
        self.assertEqual(self.edit(), "deny")
        for branch in ("main", "bad name"):
            with self.assertRaises(StoreError):
                self.agree(branch=branch)

    def test_a_worktree_shares_the_yes_and_a_throwaway_checkout_needs_none(self):
        self.agree()
        self.git("checkout", "-q", "main")
        self.git("worktree", "add", "-q", "../two", "fix/label")
        self.git("worktree", "add", "-q", "--detach", "../throwaway")
        for folder in ("two", "throwaway"):
            self.assertEqual(self.guard("Edit", {"file_path": str(self.home / folder / "a.js")}), "pass", folder)

    def test_no_pull_request_without_a_passing_check_of_the_newest_commit(self):
        create = ("gh pr create --fill", "gh api repos/acme/shop/pulls -f head=fix/label -f base=main",
                  "gh pr create --head fix/label --title x", "glab mr create -s fix/label")
        tool = ("mcp__github__create_pull_request", {"owner": "acme", "repo": "shop", "head": "fix/label"})

        def everywhere(expected):
            for command in create:
                self.assertEqual(self.run_(command), expected, command)
            self.assertEqual(self.guard(*tool, cwd=self.home), expected)

        everywhere("deny")
        self.agree()
        self.commit("a.js")
        everywhere("deny")
        self.check("failed")
        everywhere("deny")
        self.check()
        everywhere("pass")
        self.commit("a.js")
        everywhere("deny")
        self.assertEqual(self.run_("git push origin fix/label"), "deny")  # It would add an unchecked commit.
        self.check()
        self.assertEqual(self.run_("git push"), "pass")
        for command in ("gh pr list", "gh api repos/acme/shop/pulls", "gh pr view 3"):
            self.assertEqual(self.run_(command), "pass", command)

    def test_only_the_checker_checks_and_it_changes_nothing(self):
        self.agree()
        for name in ("start_check", "finish_check"):
            tool = f"mcp__plugin_steno_steno__{name}"
            self.assertEqual([self.guard(tool, {}, agent=a) for a in ("", "general-purpose", "checker", CHECKER)],
                             ["deny", "deny", "deny", "pass"])
        self.assertEqual(self.edit(agent=CHECKER), "deny")

    def test_a_pass_needs_saved_proof_of_this_commit(self):
        self.agree()
        self.commit("a.js")
        with self.assertRaisesRegex(StoreError, "No saved check"):
            self.check(run=False)
        (self.repo / "a.js").write_text("not committed", encoding="utf-8")
        with self.assertRaisesRegex(StoreError, "No saved check"):
            self.check()

    def test_every_check_covers_privacy_security_reliability_and_performance(self):
        self.agree()
        for part in (*ALWAYS, "untested"):
            with self.assertRaisesRegex(StoreError, part):
                self.check(**{part: " "})
        self.check()
        self.assertEqual(self.run_("gh pr create"), "pass")
        change = Change.find(self.repo, "fix/label")
        del change.rounds[-1]["privacy"]
        change.save()
        self.assertEqual(self.run_("gh pr create"), "deny")
        self.assertIn("privacy", self.reason)

    def test_a_risky_file_needs_a_risky_yes(self):
        self.agree()
        self.assertEqual(self.edit("src/auth/login.js"), "deny")
        self.commit("auth/login.js")  # Changed some other way.
        self.assertEqual(self.check()["risk"], "risky")
        self.assertEqual(self.run_("gh pr create"), "deny")
        self.agree("risky")
        self.assertEqual((self.edit("src/auth/login.js"), self.run_("gh pr create")), ("pass", "pass"))
        with self.assertRaisesRegex(StoreError, "only goes up"):
            self.agree("simple")

    def test_the_checker_can_raise_the_risk(self):
        self.agree()
        self.commit("a.js")
        self.assertIn("risky", self.check(risk="risky")["next"])
        self.assertEqual(self.run_("gh pr create"), "deny")

    def test_three_failures_in_a_row_stop_the_work(self):
        self.agree()
        self.commit("a.js")
        for _ in range(3):
            self.assertEqual(self.edit(), "pass")
            self.check("failed")
        self.assertEqual(self.edit(), "deny")
        self.assertIn("Decide how to go on", tools.status()["open"][0]["status"])
        self.agree()
        self.assertEqual(self.edit(), "pass")

    def test_what_was_agreed_cannot_be_edited(self):
        self.agree()
        saved = next((self.org / "gates").glob("*.json"))
        self.assertEqual(self.guard("Write", {"file_path": str(saved)}), "deny")
        for command in (f"echo {{}} > {saved}", f"cp x {saved}", f"sed -i s/a/b/ {saved}", f"python3 {HERE / 'tools.py'}",
                        f"rm -r {self.org}/gates"):
            self.assertEqual(self.run_(command), "deny", command)
        self.assertEqual(self.run_(f"cat {saved}"), "pass")

    def test_the_record_keeps_the_status_and_every_check(self):
        record = self.agree()["record"]
        self.commit("a.js")
        self.check("failed")
        self.check(untested="A slow bank. Try it in test.", confidence="low")
        self.run_("gh pr create")
        tools.status(str(self.repo), "fix/label")
        body = tools.store().read(record)["body"]
        for text in ("**Phase:** 4 of 4, Decide", "checked 2 times, last one passed; pull request opened", "**Needs you:** Look over the before and after, then merge it or send it back; Not tested: A slow bank",
                     "**Privacy:** Not touched",
                     "### Check 1 of shop: failed", "### Check 2 of shop: passed", "### Not a section", "**Asked:** fix it"):
            self.assertIn(text, body)
        tools.status(str(self.repo), "fix/label", done=True)
        self.assertEqual(tools.status()["open"], [])

    def test_the_record_says_whether_it_could_have_merged_alone(self):
        for person, more, expected in (("nothing", {}, "yes, simple"), ("nothing", {"confidence": "low"}, "no, it needed a once-over"),
                                       ("review", {}, "no, it needed a review")):
            record = self.agree(person="nothing")["record"]
            self.check(person=person, **more)
            tools.status(str(self.repo), "fix/label", decision="Merged as is, after a look.")
            body = tools.store().read(record)["body"]
            self.assertIn(f"**Could have merged alone:** {expected}", body)
        self.assertIn("**Kind:** reworded label", body)

    def test_it_works_without_an_organization_folder(self):
        with mock.patch.dict(os.environ):
            del os.environ["STENO_ORG_DIR"]
            self.assertEqual(self.edit(), "deny")
            self.assertIsNone(self.agree()["record"])
            self.assertEqual(self.edit(), "pass")
            self.commit("a.js")
            self.check()
            self.assertEqual(self.run_("gh pr create"), "pass")
            self.assertEqual(self.guard("Write", {"file_path": str(self.repo / ".git/steno/x.json")}), "deny")
            folder = tools.start_check(str(self.repo), "fix/label")["save_proof_in"]
            self.assertEqual(self.run_(f"bash {CHECK} {folder} tests -- true", agent="steno:checker"), "pass")
            self.assertEqual(self.guard("Write", {"file_path": f"{folder}/try.js"}, agent="steno:checker"), "pass")


if __name__ == "__main__":
    unittest.main()
