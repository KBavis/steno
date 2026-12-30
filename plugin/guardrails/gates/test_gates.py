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
from change import Change  # noqa: E402
from phases import TOPICS  # noqa: E402
from store import StoreError  # noqa: E402

CHECK = HERE.parents[1] / "agentic-sdlc/change/run-check.sh"
CHECKER = "steno:checker"
NO = {name: {"answer": "no", "why": "Looked at every caller."} for name in tools.questions([{"file": "a", "kinds": [], "areas": []}])}


class GatesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.org, self.repo = self.home / "org", self.home / "shop"
        self.org.mkdir()
        (self.org / "settings.md").write_text("- **risky-files:** billing/*\n\n## shop\n- **repos:** shop\n- **required-checks:** true\n", encoding="utf-8")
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
        return tools.git(self.repo, "rev-parse", "HEAD")

    def call(self, name, **given):
        return tools.CALLS[name](**given)

    def change(self):
        return Change.find(self.repo, "fix/label")

    def ask(self, **more):
        return self.call("request", **{"request": "fix it", "title": "Fix the label", "repos": [str(self.repo)], "branch": "fix/label", **more})["change"]

    def agree(self, files=("a.js",), number=None):
        number = number or self.ask()
        self.call("understand", change=number, found="One label.", sources="a.js", not_seen="nothing", files=list(files))
        self.call("agree", change=number, goal="A right label.", done_when="It reads Email", plan="One line.", files=list(files),
                  edge_cases="None, it's text.", tests="Read it", undo="Revert it")
        return number

    def run_check(self, step="tests", command="true", place="tests"):
        subprocess.run(["bash", CHECK, str(tools.folder(self.change(), "shop", place)), step, "--", *(["bash", "-c", command] if " " in command else [command])], cwd=self.repo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def try_(self, **more):
        number = self.change().id
        self.call("built", change=number, summary="Changed the label.", **more)
        self.run_check()
        return self.call("tested", change=number)

    def review(self, result="passed", run=True, **more):
        self.call("start_review", repo=str(self.repo), branch="fix/label")
        if run:
            self.run_check("promise", place="review")
        return self.call("finish_review", **{"repo": str(self.repo), "branch": "fix/label", "commit": self.tip(), "result": result, "untested": "nothing",
                         "confidence": "high, its test ran", "summary": "All fine.", "answers": NO, **{t: "Not touched, text only." for t in TOPICS}, **more})

    def through_review(self, files=("a.js",)):
        number = self.agree(files)
        self.commit("a.js")
        self.try_()
        self.review()
        return number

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
        commands = ("git commit -am x", "echo x > a.js", "cd .. && git -C shop commit -m x")
        self.assertEqual(self.edit(), "deny")
        number = self.ask()
        for command in commands:
            self.assertEqual(self.run_(command), "deny", command)
        self.assertIn("still in Understand", self.reason)
        for command in ("git status", "git checkout -b other", "node --test > /dev/null", "ls > ../notes.txt"):
            self.assertEqual(self.run_(command), "pass", command)
        self.agree(number=number)
        self.assertEqual((self.edit(), self.edit("new/deep/file.js"), self.run_("git commit -am x")), ("pass",) * 3)

    def test_a_yes_covers_one_branch_only(self):
        self.agree()
        self.git("checkout", "-q", "-b", "other")
        self.assertEqual(self.edit(), "deny")
        self.git("checkout", "-q", "main")
        self.assertEqual(self.edit(), "deny")
        for branch in ("main", "bad name"):
            with self.assertRaises(StoreError):
                self.ask(branch=branch)

    def test_a_worktree_shares_the_yes_and_a_throwaway_checkout_needs_none(self):
        self.agree()
        self.git("checkout", "-q", "main")
        self.git("worktree", "add", "-q", "../two", "fix/label")
        self.git("worktree", "add", "-q", "--detach", "../throwaway")
        for folder in ("two", "throwaway"):
            self.assertEqual(self.guard("Edit", {"file_path": str(self.home / folder / "a.js")}), "pass", folder)

    def test_no_pull_request_without_proof_for_the_newest_commit(self):
        tool = ("mcp__github__create_pull_request", {"owner": "acme", "repo": "shop", "head": "fix/label"})

        def everywhere(expected):
            for command in ("gh pr create --fill", "gh api repos/acme/shop/pulls -f head=fix/label -f base=main", "glab mr create -s fix/label"):
                self.assertEqual(self.run_(command), expected, command)
            self.assertEqual(self.guard(*tool, cwd=self.home), expected)

        everywhere("deny")
        self.agree()
        self.commit("a.js")
        self.try_()
        everywhere("deny")
        self.assertIn("Review, Classify", self.reason)
        self.review()
        everywhere("pass")
        self.commit("a.js")
        everywhere("deny")
        self.assertEqual(self.run_("git push origin fix/label"), "deny")  # It would add an unchecked commit.
        self.try_()
        self.review()
        self.assertEqual(self.run_("git push"), "pass")
        for command in ("gh pr list", "gh api repos/acme/shop/pulls", "gh pr view 3"):
            self.assertEqual(self.run_(command), "pass", command)

    def test_only_the_checker_reviews_and_it_changes_nothing(self):
        self.agree()
        for name in ("start_review", "finish_review"):
            tool = f"mcp__plugin_steno_steno__{name}"
            self.assertEqual([self.guard(tool, {}, agent=a) for a in ("", "general-purpose", "checker", CHECKER)], ["deny", "deny", "deny", "pass"])
        self.assertEqual(self.edit(agent=CHECKER), "deny")

    def test_checks_count_only_when_saved_for_this_exact_commit(self):
        number = self.agree()
        self.commit("a.js")
        self.call("built", change=number, summary="Done.")
        with self.assertRaisesRegex(StoreError, "shop: true"):
            self.call("tested", change=number)
        (self.repo / "a.js").write_text("not committed", encoding="utf-8")
        self.run_check()
        with self.assertRaisesRegex(StoreError, "clean folder"):
            self.call("tested", change=number)
        with self.assertRaisesRegex(StoreError, "None of the project"):
            self.call("tested", change=number, could_not_run={"true": "It needs a database we don't have."})

    def test_a_failed_or_unreliable_check_shows(self):
        number = self.agree()
        self.commit("a.js")
        self.call("built", change=number, summary="Done.")
        self.run_check()
        self.run_check("flaky", "test -e ../flag || { touch ../flag; false; }")
        self.run_check("lint", "false")
        done = self.call("tested", change=number)
        self.assertEqual((done["result"], {c["name"]: c["outcome"] for c in done["checks"]}["shop: false"]), ("failed", "failed"))
        self.assertEqual(self.change().phase, "Build")

    def test_a_key_in_the_code_fails_and_personal_data_is_shown(self):
        self.agree(["a.js", "b.js"])
        self.commit("a.js")
        (self.repo / "b.js").write_text('mail("pat@realshop.com")\n', encoding="utf-8")
        self.git("add", "-A"), self.git("commit", "-qm", "b")
        self.assertEqual({c["name"]: c["outcome"] for c in self.try_()["checks"]}["no personal data added"], "needs a look")
        (self.repo / "b.js").write_text('password = "' + "hunter2" * 2 + '"\n', encoding="utf-8")
        self.git("commit", "-qam", "c")
        done = self.try_()
        self.assertEqual(done["result"], "failed")
        self.assertNotIn("hunter2", json.dumps(done))

    def test_files_outside_the_plan_are_explained(self):
        number = self.agree()
        self.commit("a.js"), self.commit("b.js")
        with self.assertRaisesRegex(StoreError, "shop: b.js"):
            self.call("built", change=number, summary="Done.")
        self.call("built", change=number, summary="Done.", extra_files={"b.js": "It held the same label."})

    def test_a_dangerous_file_has_to_be_in_the_plan(self):
        self.agree()
        for name in ("src/login.js", "billing/total.js", "Dockerfile"):
            self.assertEqual(self.edit(name), "deny", name)
        number = self.agree(["a.js", "src/login.js"], self.change().id)
        self.assertEqual(self.edit("src/login.js"), "pass")
        self.commit("a.js"), self.commit("src/login.js")
        with self.assertRaisesRegex(StoreError, "shop: break"):
            self.try_()
        self.run_check("break-in", "test 1 = 1")
        self.assertEqual(self.call("tested", change=number)["result"], "passed")

    def test_a_review_covers_everything(self):
        self.agree()
        self.commit("a.js")
        self.try_()
        for topic in TOPICS:
            with self.assertRaisesRegex(StoreError, topic):
                self.review(**{topic: " "})
        with self.assertRaisesRegex(StoreError, "worst outcome"):
            self.review(answers={})
        self.git("checkout", "-q", "main"), self.git("checkout", "-q", "fix/label")
        self.assertEqual(self.review()["result"], "passed")

    def test_a_pass_needs_the_reviewers_own_proof(self):
        self.agree()
        self.commit("a.js")
        self.try_()
        with self.assertRaisesRegex(StoreError, "No saved check"):
            self.review(run=False)

    def test_a_change_that_turns_out_riskier_needs_attempts_to_break_it(self):
        self.agree()
        self.commit("a.js")
        self.try_()
        worse = {**NO, "worst outcome": {"answer": "yes", "why": "Orders could go missing."}}
        with self.assertRaisesRegex(StoreError, "break it"):
            self.review(answers=worse)
        self.run_check("break-orders", place="review")
        self.review(answers=worse)
        self.assertEqual(self.change().proof("Classify")["rating"], "high")

    def test_the_rating_is_hidden_until_the_person_makes_their_own_call(self):
        number = self.agree()
        self.commit("a.js")
        self.try_()
        self.assertIn("hidden", self.review()["rating"])
        with self.assertRaisesRegex(StoreError, "low, medium or high"):
            self.call("hand_over", change=number, decision="merged", reason="Looks right")
        done = self.call("hand_over", change=number, decision="merged", reason="Looks right", call="high")
        self.assertEqual((done["steno_rated_it"]["rating"], self.call("status")["open"]), ("medium", []))  # No area map yet.
        self.assertIn("too low", done["compared"])
        self.assertEqual(self.edit(), "deny")

    def test_sent_back_returns_to_build(self):
        number = self.through_review()
        self.run_("gh pr create")
        self.assertIn("Merge it", self.call("status")["open"][0]["needs_you"])
        self.call("hand_over", change=number, decision="sent back", reason="Wrong word", call="medium")
        self.assertIn("4 of 10, Build", self.call("status", change=number)["phase"])
        self.assertEqual(self.edit(), "pass")

    def test_three_failures_stop_the_work_until_the_next_yes(self):
        number = self.agree()
        self.commit("a.js")
        for _ in range(3):
            self.assertEqual(self.edit(), "pass")
            self.try_()
            done = self.review("failed")
        self.assertIn("Stop", done["next"])
        self.assertEqual(self.edit(), "deny")
        self.agree(number=number)
        self.assertEqual(self.edit(), "pass")

    def test_what_was_saved_cannot_be_edited(self):
        self.agree()
        saved = self.org / "gates/steno.db"
        self.run_check()
        log = next((self.org / "gates").rglob("*.log"))
        self.assertEqual([self.guard("Write", {"file_path": str(p)}) for p in (saved, log, log.with_name("new.log"))], ["deny"] * 3)
        for command in (f"echo x > {saved}", f"sqlite3 {saved} 'delete from changes'", f"rm {log}", f"python3 {HERE / 'tools.py'}", f"rm -r {self.org}/gates"):
            self.assertEqual(self.run_(command), "deny", command)
        self.assertEqual(self.run_(f"cat {log}"), "pass")

    def test_the_person_sees_the_files_and_a_rating_no_agent_wrote(self):
        number = self.ask()
        self.call("understand", change=number, found="x", sources="x", not_seen="x", files=["login.js"])
        call = {"tool_name": "mcp__plugin_steno_steno__agree", "tool_input": {"change": number, "files": ["login.js"], "goal": "Sign in"}}
        done = subprocess.run([sys.executable, HERE.parents[1] / "hooks/ask_person.py"], input=json.dumps(call), cwd=self.repo, capture_output=True, text=True, check=True)
        reason = json.loads(done.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
        for text in ("Fix the label", "Files: login.js", "First rating: high. It can change who gets in", "Goal: Sign in"):
            self.assertIn(text, reason)

    def test_overlapping_work_and_the_ticket_show_up(self):
        self.agree()
        db = self.change().db
        tools.related.__globals__["remember"](db, "project", name="Clear labels")
        tools.related.__globals__["remember"](db, "ticket", source="fizzy", key="WEB-1", title="Labels", project="Clear labels")
        self.git("branch", "other", "main")
        other = self.ask(branch="other", title="Another")
        given = {"change": other, "found": "x", "sources": "x", "not_seen": "x", "files": ["a.js"]}
        self.assertEqual(self.call("understand", ticket="WEB-1", **given)["same_files"]["open_changes"], [{"change": 1, "title": "Fix the label"}])
        self.assertEqual(self.call("status", change=other)["project"], "Clear labels")
        with self.assertRaisesRegex(StoreError, "0 tickets"):
            self.call("understand", ticket="WEB-2", **given)

    def test_a_review_nobody_agreed_to_is_only_advice(self):
        self.commit("a.js")
        start = self.call("start_review", repo=str(self.repo), branch="fix/label")
        self.assertIn("advice", start["agreed"])
        given = {"repo": str(self.repo), "branch": "fix/label", "commit": self.tip(), "result": "passed", "untested": "nothing", "confidence": "high", "summary": "Fine", "answers": NO}
        self.assertFalse(self.call("finish_review", **given, **{t: "Text only, nothing else." for t in TOPICS})["saved"])

    def test_three_waiting_changes_are_mentioned_before_a_new_one(self):
        def start(n):
            return self.call("request", request="fix it", title=f"Fix {n}", repos=[str(self.repo)], branch=f"fix/{n}")
        for n in range(3):
            self.call("status", change=start(n)["change"], needs_you="Pick a color")
        self.assertEqual(len(start(3)["already_waiting"]["changes"]), 3)
        with (self.org / "settings.md").open("a", encoding="utf-8") as file:
            file.write("- **waiting-limit:** 4\n")
        self.assertNotIn("already_waiting", start(4))
        (self.repo).rename(self.home / "moved")  # An old change whose repository is gone doesn't get in the way.
        self.git("init", "-q", "-b", "main", str(self.home / "other"), at=self.home)
        self.assertIn("change", self.call("request", request="x", title="x", repos=[str(self.home / "other")], branch="fix/x"))

    def test_it_works_without_an_organization_folder(self):
        with mock.patch.dict(os.environ), mock.patch("os.getcwd", return_value=str(self.repo)):
            del os.environ["STENO_ORG_DIR"]
            self.assertEqual(self.edit(), "deny")
            self.through_review()
            self.assertEqual(self.run_("gh pr create"), "pass")
            self.assertEqual(self.guard("Write", {"file_path": str(self.repo / ".git/steno/steno.db")}), "deny")
            place = tools.folder(self.change(), "shop", "review")
            self.assertEqual(self.run_(f"bash {CHECK} {place} tests -- true", agent=CHECKER), "pass")
            self.assertEqual(self.guard("Write", {"file_path": f"{place}/try.js"}, agent=CHECKER), "pass")


if __name__ == "__main__":
    unittest.main()
