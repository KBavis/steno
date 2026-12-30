"""Run with: python3 -m unittest discover plugin/context-layer/database"""
import sqlite3
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from database import VERSIONS, Database, DatabaseError  # noqa: E402


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "new/steno.db"

    def open(self):
        db = Database(self.path)
        self.addCleanup(db.close)
        return db

    def test_opening_twice_keeps_what_is_there(self):
        with self.open().writing() as link:
            link.execute("INSERT INTO changes (title) VALUES ('Fix the label')")
        self.assertEqual([r["title"] for r in self.open().rows("SELECT title FROM changes")], ["Fix the label"])

    def test_several_can_open_a_new_one_at_once(self):
        def visit(number):
            db = Database(self.path)
            with db.writing() as link:
                link.execute("INSERT INTO changes (title) VALUES (?)", (str(number),))
            db.close()
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(visit, range(16)))
        self.assertEqual(len(self.open().rows("SELECT * FROM changes")), 16)

    def test_a_failure_saves_nothing(self):
        db = self.open()
        with self.assertRaises(ValueError), db.writing() as link:
            link.execute("INSERT INTO changes (title) VALUES ('half')")
            raise ValueError
        self.assertEqual(db.rows("SELECT * FROM changes"), [])

    def test_a_newer_database_is_left_alone(self):
        self.open().link.execute(f"PRAGMA user_version = {len(VERSIONS) + 1}")
        with self.assertRaisesRegex(DatabaseError, "newer Steno"):
            self.open()

    def test_proof_is_never_changed_or_deleted(self):
        link = self.open().link
        link.execute("INSERT INTO changes (title) VALUES ('x')")
        link.execute("INSERT INTO proof (change_id, phase, result, saved_by, commits, content) VALUES (1, 'Test', 'failed', 'script', '{}', '{}')")
        for command in ("UPDATE proof SET result = 'passed'", "DELETE FROM proof"):
            with self.assertRaisesRegex(sqlite3.IntegrityError, "never"):
                link.execute(command)


if __name__ == "__main__":
    unittest.main()
