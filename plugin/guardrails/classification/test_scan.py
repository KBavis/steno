"""Run with: python3 -m unittest discover plugin/guardrails/classification"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scan import has_key, has_personal_data, scan  # noqa: E402


class ScanTest(unittest.TestCase):
    def test_keys(self):
        # Put together here, so this file doesn't look like it holds one.
        for line in ("AKIA" + "ABCDEFGHIJKLMNOP", "-----BEGIN RSA " + "PRIVATE KEY-----", 'api_key: "' + "q8Zr71LmPw02" + '"'):
            self.assertTrue(has_key(line), line)
        for line in ('password = os.environ["PASSWORD"]', 'token = "your-token-here"', 'secret: "${SECRET_VALUE}"', "password = read_password()"):
            self.assertFalse(has_key(line), line)

    def test_personal_data(self):
        for line in ("pat@realshop.com", "ssn 219-09-9999", "card 4111 1111 1111 1111"):
            self.assertTrue(has_personal_data(line), line)
        for line in ("pat@example.com", "a@shop.example", "2026-12-29", "id 1234567890123456", "555-1234", "0000 0000 0000 0000"):
            self.assertFalse(has_personal_data(line), line)

    def test_it_says_where_but_not_what(self):
        file = {"path": "a.js", "status": "M", "added": ["pat@realshop.com"], "binary": False}
        self.assertEqual([(c["outcome"], c["proof"]) for c in scan([file])], [("passed", "Searched every added line"), ("needs a look", "Possibly in a.js")])
        self.assertIn("Couldn't read b.png", scan([{"path": "b.png", "status": "A", "added": [], "binary": True}])[0]["proof"])


if __name__ == "__main__":
    unittest.main()
