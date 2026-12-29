"""Run with: python3 -m unittest discover plugin/context-layer/tools"""
import tempfile
import threading
import unittest
from pathlib import Path

from store import Store, StoreError

HERE = Path(__file__).parent


class StoreTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root, self.store = Path(temp.name), Store(temp.name)

    def fact(self, **more):
        return self.store.record(**{"title": "Refund window", "pillar": "rules",
                                    "body": "Refunds close after 30 days.", **more})

    def test_an_entry_is_a_guess_until_confirmed_and_again_after_a_change(self):
        entry_id = self.fact(source="https://example.com/policy", by="agent")["id"]
        self.assertEqual(self.store.read(entry_id)["status"], "guess")
        self.store.confirm(entry_id, by="Ada")
        self.assertEqual(self.store.read(entry_id)["status"], "confirmed")
        self.store.record(id=entry_id, body="Refunds close after 60 days.")
        entry = self.store.read(entry_id)
        self.assertEqual((entry["status"], entry["source"]), ("guess", "https://example.com/policy"))

    def test_several_are_confirmed_together_or_not_at_all(self):
        ids = [self.fact(title=title)["id"] for title in ("One", "Two")]
        for wrong in ([*ids, "rules/none"], [], ids[0]):
            with self.assertRaises(StoreError):
                self.store.confirm(by="Ada", ids=wrong)
        self.assertEqual(self.store.search(status="guess")["total"], 2)
        self.assertEqual(self.store.confirm(by="Ada", ids=[*ids, ids[0]])["ids"], ids)
        self.assertEqual(self.store.search(status="confirmed")["total"], 2)

    def test_a_page_marked_confirmed_without_a_source_is_a_guess(self):
        (self.root / "domain").mkdir()
        (self.root / "domain/a.md").write_text("---\nid: domain/a\nstatus: confirmed\nsource:\n---\nHi")
        self.assertEqual(self.store.read("domain/a")["status"], "guess")

    def test_hidden_files_and_saved_proof_are_not_entries(self):
        for name in ("a.evidence/round-1/note.md", ".a.md"):
            path = self.root / "history/changes" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Proof")
        self.assertEqual(self.store.search()["total"], 0)

    def test_read_says_where_the_file_is(self):
        self.assertTrue(Path(self.store.read(self.fact()["id"])["file"]).is_file())

    def test_search_filters_and_puts_title_matches_first(self):
        self.fact()
        self.store.record(title="Returns", pillar="domain", body="A refund starts here.")
        self.assertEqual([r["id"] for r in self.store.search("refund")["results"]],
                         ["rules/refund-window", "domain/returns"])
        self.assertEqual(self.store.search("refund", pillar="domain")["total"], 1)
        self.assertEqual(self.store.search("refund parrots")["total"], 0)

    def test_a_project_lists_its_decisions_and_changes(self):
        self.store.record(title="Add gift cards", pillar="history", kind="project", body="Goal")
        change = self.store.record(title="Card table", pillar="history", kind="change",
                                   project="add-gift-cards", body="Done")
        self.assertRegex(change["file"], r"^history/projects/add-gift-cards/changes/\d{4}-.*card-table")
        project = self.store.read("history/add-gift-cards")
        self.assertEqual([e["id"] for e in project["entries"]], [change["id"]])
        with self.assertRaises(StoreError):
            self.store.record(title="X", pillar="history", kind="change", project="nope", body="")

    def test_changing_one_section_keeps_the_others(self):
        entry_id = self.fact(body="## 1. Request\n\nAsk\n\n## 2. Plan\n\n```\n## not a heading\n```")["id"]
        self.store.record(id=entry_id, section="request", body="More", append=True)
        self.store.record(id=entry_id, section="Checks run", body="Passed")
        self.assertEqual(self.store.read(entry_id)["body"],
                         "## 1. Request\n\nAsk\n\nMore\n\n## 2. Plan\n\n```\n## not a heading\n```"
                         "\n\n## Checks run\n\nPassed")

    def test_a_filled_in_template_works_as_a_body(self):
        body = "---\nid: x\nstatus: confirmed\n---\n\n## 3. Context used\n\n| Step |\n|---|"
        entry_id = self.fact(body=body)["id"]
        self.store.record(id=entry_id, section="Context used", body="| Planning |", append=True)
        entry = self.store.read(entry_id)
        self.assertEqual((entry["id"], entry["status"]), ("rules/refund-window", "guess"))
        self.assertTrue(entry["body"].endswith("|---|\n| Planning |"))

    def test_nothing_is_overwritten_or_written_outside_the_folder(self):
        self.fact()
        with self.assertRaises(StoreError):
            self.fact()
        path = self.fact(title="../../escape\nstatus: confirmed")
        self.assertEqual(path["file"], "rules/escape-status-confirmed.md")
        self.assertEqual(self.store.read(path["id"])["status"], "guess")

    def test_closing_a_gap_needs_the_entry_that_fills_it(self):
        gap = self.store.gaps("add", missing="Who approves refunds?", part="rules", who="Ada")["gap"]
        with self.assertRaises(StoreError):
            self.store.gaps("close", gap=gap, entry="rules/none")
        self.store.gaps("close", gap=gap, entry=self.fact()["id"])
        self.assertEqual(self.store.gaps()["open"], [])
        self.assertEqual(self.store.gaps("add", missing="Next")["gap"], "G2")

    def test_several_agents_can_add_at_once(self):
        jobs = [threading.Thread(target=self.store.gaps, args=("add", f"Q{n}")) for n in range(12)]
        [job.start() for job in jobs]
        [job.join() for job in jobs]
        self.assertEqual(len(self.store.gaps()["open"]), 12)

    def test_a_folder_inside_the_steno_repository_is_refused(self):
        with self.assertRaises(StoreError):
            Store(HERE)


if __name__ == "__main__":
    unittest.main()
