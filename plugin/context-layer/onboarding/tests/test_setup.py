import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STENO = Path(__file__).resolve().parents[4]


@unittest.skipIf(os.name == "nt", "setup.sh runs in WSL on Windows")
class SetupTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.claude("2.1.400")
        self.zshrc = self.home / ".zshrc"

    def claude(self, version, finds="onboarding"):
        fake = self.home / "bin/claude"
        fake.parent.mkdir(exist_ok=True)
        fake.write_text(f'#!/bin/sh\n[ "$1" = --version ] && echo "{version} (Claude Code)" && exit\n[ "$3" = plugin ] && echo "Skills {finds}" && exit\necho "started: $*"\n')
        fake.chmod(0o755)

    def run_it(self, *args, shell="/bin/zsh", **env):
        given = {"HOME": str(self.home), "PATH": f"{self.home}/bin:{Path(sys.executable).parent}:/usr/bin:/bin", "SHELL": shell, **env}
        return subprocess.run([str(STENO / "setup.sh"), *args], env=given, capture_output=True, text=True)

    def test_it_replaces_lines_added_by_hand_and_can_run_twice(self):
        self.zshrc.write_text('PATH=$PATH:/x\nexport STENO_ORG_DIR=~/steno-org\nalias steno="claude --plugin-dir ~/projects/steno/plugin"\nalias ll="ls -l"')
        for _ in range(2):
            done = self.run_it()
            self.assertEqual(done.returncode, 0, done.stderr)
        text = self.zshrc.read_text()
        self.assertTrue(text.startswith('PATH=$PATH:/x\nalias ll="ls -l"\n'))
        self.assertEqual((text.count("STENO_ORG_DIR"), text.count("alias steno")), (1, 1))
        self.assertTrue((self.home / "steno-org").is_dir())
        started = subprocess.run(["bash", "-c", f"shopt -s expand_aliases\nsource {self.zshrc}\nsteno --resume x"], capture_output=True, text=True,
                                 env={"HOME": str(self.home), "PATH": f"{self.home}/bin:/usr/bin:/bin"})
        self.assertIn(f"started: --plugin-dir {STENO}/plugin --resume x", started.stdout, started.stderr)

    def test_it_keeps_the_folder_already_in_use(self):
        self.assertIn(f"{self.home}/my notes", self.run_it(STENO_ORG_DIR=f"{self.home}/my notes").stdout)
        self.assertIn("my notes'", self.zshrc.read_text())

    def test_it_stops_before_changing_anything(self):
        for words, args, prepare in (("is public", [str(STENO / "notes")], lambda: None), ("claude update", [], lambda: self.claude("2.1.200")), ("can't load Steno", [], lambda: self.claude("2.1.400", "nothing"))):
            prepare()
            done = self.run_it(*args)
            self.assertEqual(done.returncode, 1)
            self.assertIn(words, done.stderr)
        self.assertFalse(self.zshrc.exists() or (STENO / "notes").exists())


if __name__ == "__main__":
    unittest.main()
