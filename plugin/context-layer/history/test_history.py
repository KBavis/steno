"""Run with: python3 -m unittest discover plugin/context-layer/history"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "database")]
import github  # noqa: E402
from database import Database  # noqa: E402
from history import HistoryError, related, remember, search  # noqa: E402


def pull(number, title="Fix it", branch="x", state="closed", merged="2030-01-01T00:00:00Z", body="", updated="2030-01-02T00:00:00Z"):
    return {"number": number, "title": title, "user": {"login": "sam"}, "state": state, "merged_at": merged, "created_at": f"2030-01-0{number % 9 + 1}T00:00:00Z",
            "updated_at": updated, "html_url": f"https://x.example/{number}", "head": {"ref": branch, "sha": "h"}, "merge_commit_sha": f"m{number}", "body": body}


class HistoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.db = Database(self.home / "steno.db")
        self.addCleanup(self.db.close)
        self.pulls, self.files, self.calls = [], {}, []
        self.issues = [{"number": 7, "title": "Slow page, says pat@realshop.com", "state": "open", "html_url": "u", "updated_at": "2030-01-02T00:00:00Z"},
                       {"number": 1, "title": "A pull request", "state": "open", "html_url": "u", "updated_at": "2030-01-02T00:00:00Z", "pull_request": {}}]
        patch = mock.patch.object(github, "gh", self.gh)
        patch.start()
        self.addCleanup(patch.stop)

    def gh(self, path):
        self.calls.append(path)
        if "/files" in path:
            return [{"filename": f, "additions": 1, "deletions": 2} for f in self.files[int(path.split("/")[4])]]
        return self.issues if "/issues" in path else self.pulls

    def sync(self, *pulls, **more):
        self.pulls = [p for p, _ in pulls]
        self.files = {p["number"]: files for p, files in pulls}
        return github.sync(self.db, "acme/shop", **more)

    def keys(self, number):
        return {(r["key"], r["found_in"]) for r in self.db.rows("SELECT t.key, l.found_in FROM ticket_links l JOIN tickets t ON t.id = l.ticket_id "
                                                                "JOIN pull_requests p ON p.id = l.pull_request_id WHERE p.number = ?", number)}

    def test_same_files_find_earlier_and_open_work_with_the_reason(self):
        self.sync((pull(1, "Fix total #7"), ["total.js", "a.js"]), (pull(2, state="open", merged=None), ["total.js"]), (pull(3, merged=None), ["total.js"]), (pull(4), ["b.js"]))
        remember(self.db, "project", name="Speed")
        remember(self.db, "ticket", source="github:acme/shop", key="7", project="speed")
        found = related(self.db, {"acme/shop": ["total.js", "a.js"]})
        self.assertEqual([p["pull_request"] for p in found["open_work"]], ["acme/shop#2"])
        self.assertEqual([(p["pull_request"], p["same_files"], p["tickets"], p["projects"]) for p in found["earlier"]],
                         [("acme/shop#1", ["total.js", "a.js"], ["7 Slow page, says [email]"], ["Speed"])])
        self.assertEqual(related(self.db, {"acme/other": ["total.js"]})["earlier"], [])

    def test_tickets_are_found_in_branch_title_or_description(self):
        remember(self.db, "ticket", source="fizzy", key="WEB-12")
        self.sync((pull(1, branch="WEB-12-total", title="WEB-12 and #7"), ["a"]), (pull(2, body="Closes #7. Like #1 and ABC-9"), ["a"]), (pull(3), ["a"]))
        self.assertEqual([self.keys(n) for n in (1, 2, 3)], [{("WEB-12", "branch"), ("7", "title")}, {("7", "description")}, set()])

    def test_a_new_way_of_linking_applies_to_old_ones_but_keeps_what_a_person_linked(self):
        self.sync((pull(1, title="#7", branch="t-7"), ["a"]), (pull(2), ["a"]))
        remember(self.db, "link", repository="acme/shop", number=2, source="github:acme/shop", key="7", confirmed_by="Sam")
        self.sync((pull(1, title="#7", branch="t-7"), ["a"]), (pull(2), ["a"]), patterns=[r"t-(\d+)"], again=True)
        self.assertEqual([self.keys(n) for n in (1, 2)], [{("7", "branch")}, {("7", "a person")}])

    def test_a_second_sync_reads_only_what_changed(self):
        self.sync((pull(1), ["a"]))
        self.calls.clear()
        self.assertEqual(self.sync((pull(1), ["a"]))["pull_requests"], 0)
        self.assertFalse([c for c in self.calls if "/files" in c])
        done = self.sync((pull(1, "New title", updated="2030-01-03T00:00:00Z"), ["b"]))
        self.assertEqual((done["pull_requests"], related(self.db, {"acme/shop": ["a"]})["earlier"]), (1, []))

    def test_a_local_copy_saves_requests(self):
        def git(*args):
            return subprocess.run(["git", "-C", str(self.home), "-c", "user.name=a", "-c", "user.email=a@b.example", *args], check=True, capture_output=True, text=True).stdout.strip()
        git("init", "-q")
        for text in "ab":
            (self.home / "página.js").write_text(text, encoding="utf-8")
            git("add", "página.js"), git("commit", "-qm", text)
        merged = {**pull(1), "merge_commit_sha": git("rev-parse", "HEAD")}
        self.sync((merged, []), clone=self.home)
        self.assertEqual(len(related(self.db, {"acme/shop": ["página.js"]})["earlier"]), 1)
        self.assertFalse([c for c in self.calls if "/files" in c])

    def test_nothing_personal_or_long_is_kept(self):
        self.sync((pull(1, "Ask pat@realshop.com", body="Call Pat Smith"), ["a"]))
        self.db.close()
        saved = (self.home / "steno.db").read_bytes()
        self.assertFalse(b"realshop" in saved or b"Smith" in saved)

    def test_searching(self):
        self.sync((pull(1, "Fix total #7"), ["src/total.js"]))
        remember(self.db, "area", name="Pages", worst="A wrong price", files=["Acme/Shop: src/"])
        remember(self.db, "incident", title="Prices were blank", cause="A missing total", area="Pages", happened="2030-02-01")
        remember(self.db, "decision", title="Round totals up", why="The tax office asks for it")
        self.assertEqual({r["kind"] for r in search(self.db, "total")["results"]}, {"pull request", "incident", "decision"})
        self.assertEqual([r["pull_request"] for r in search(self.db, file="total.js")["results"]], ["acme/shop#1"])
        self.assertEqual(search(self.db, "price", kind="area")["results"][0]["files"], "acme/shop: src/")
        self.assertEqual(search(self.db, "total nothing")["results"], [])

    def test_updating_keeps_the_rest_and_an_edited_area_needs_checking_again(self):
        remember(self.db, "area", name="Pages", worst="A wrong price", files=["acme/shop: src/"], confirmed_by="Sam")
        remember(self.db, "area", name="Pages", relied_on_by="Everyone")
        area = search(self.db, kind="area")["results"][0]
        self.assertEqual((area["worst"], area["files"], area.get("confirmed_by")), ("A wrong price", "acme/shop: src/", None))

    def test_mistakes_say_what_to_do(self):
        for given, words in (({"kind": "ticket", "key": "1"}, "needs source"), ({"kind": "project", "name": "a", "why": "b"}, "has no why"), ({"kind": "party"}, "kind is one of"),
                             ({"kind": "incident", "title": "a", "area": "none"}, "Remember it first"), ({"kind": "area", "name": "a", "files": ["src/"]}, "owner/name"),
                             ({"kind": "link", "repository": "a/b", "number": 1, "source": "x", "key": "1"}, "sync")):
            with self.assertRaisesRegex(HistoryError, words):
                remember(self.db, **given)
        with self.assertRaisesRegex(github.SyncError, "owner/name"):
            github.sync(self.db, "shop")


if __name__ == "__main__":
    unittest.main()
