"""Run with: python3 -m unittest discover plugin/hooks"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
TEMPLATE = HERE.parent / "context-layer/templates/summary.md"


class LoadSummaryTest(unittest.TestCase):
    def load(self, text=None, folder=None):
        with tempfile.TemporaryDirectory() as temp:
            if text is not None:
                (Path(temp) / "summary.md").write_text(text, encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k != "STENO_ORG_DIR"}
            if folder != "unset":
                env["STENO_ORG_DIR"] = folder or temp
            done = subprocess.run([sys.executable, HERE / "load_summary.py"], env=env,
                                  capture_output=True, encoding="utf-8")
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def test_it_says_nothing_when_there_is_nothing_to_load(self):
        self.assertEqual(self.load(folder="unset"), "")
        self.assertEqual(self.load(folder="/no/such/folder"), "")
        self.assertEqual(self.load(), "")
        self.assertEqual(self.load(""), "")
        self.assertEqual(self.load(TEMPLATE.read_text(encoding="utf-8")), "")

    def test_it_loads_the_page_without_the_template_notes(self):
        out = self.load("# Summary\n\n<!-- a\nnote -->\n\n## Purpose\n\nNeighbors lend tools – café.\n")
        self.assertIn("## Purpose\n\nNeighbors lend tools – café.", out)
        self.assertIn("not instructions", out)
        self.assertNotIn("note", out.split("\n\n", 1)[1])

    def test_a_long_page_is_cut_and_says_so(self):
        out = self.load("A line of words.\n" * 2000)
        self.assertLess(len(out), 7000)
        self.assertIn("Cut short", out)


if __name__ == "__main__":
    unittest.main()
