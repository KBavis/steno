"""Run with: python3 -m unittest discover plugin/guardrails/permissions"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from settings import Settings


class SettingsTest(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, STENO_ORG_DIR=folder):
            if text is not None:
                (Path(folder) / "settings.md").write_text(text, encoding="utf-8")
            return Settings()

    def test_lists_come_from_every_part(self):
        found = self.load("- **names:** a; b\n## System: X\n- **names:** c\n- **names:** unknown\n")
        self.assertEqual(found.every("names"), ["a", "b", "c"])

    def test_merging_needs_a_plain_yes_from_every_system_with_the_repo(self):
        part = "## System: {0}\n- **repos:** {1}\n- **agents-may-merge:** {2}\n"
        found = self.load(part.format("X", "web, lib, acme/api", "yes") + part.format("Y", "lib, etl", "no")
                          + part.format("Z", "docs", "yes, sometimes") + "## System: W\n- **repos:** none-given\n")
        for repo in ("web", "https://git.example/acme/Web.git", "git@git.example:acme/web", "acme/api"):
            self.assertTrue(found.may_merge(repo), repo)
        for repo in ("lib", "etl", "docs", "none-given", "other/api", "unlisted", "", None):
            self.assertFalse(found.may_merge(repo), repo)

    def test_no_file_means_no_merging(self):
        self.assertFalse(self.load(None).may_merge("web"))
        self.assertEqual(self.load(None).every("names"), [])


if __name__ == "__main__":
    unittest.main()
