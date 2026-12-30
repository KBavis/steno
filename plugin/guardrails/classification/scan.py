"""Looks for keys and personal data in the lines a change adds. It never repeats what it found, only where."""
import re

KEYS = re.compile(r"AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{36}|github_pat_\w{50}|sk_live_\w{16}|sk-ant-[\w-]{20}|xox[abprs]-[\w-]{10}|AIza[\w-]{35}")
TYPED_IN = re.compile(r"(password|passwd|secret|api_?key|access_?key|token)[\"']?\s*(?::|=|=>|:=)\s*[\"']([^\"'\s]{8,})[\"']", re.I)
FAKE = re.compile(r"example|sample|test|fake|dummy|placeholder|change_?me|your|xxx|\*\*\*|[<${}]|env", re.I)
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
SSN = re.compile(r"(?<![\d-])(?!000|666|9)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\d-])")
CARD = re.compile(r"(?<![\d.-])\d(?:[ -]?\d){12,18}(?![\d.-])")


def is_card(text):
    digits = [int(d) for d in re.sub(r"\D", "", text)][::-1]
    return digits[-1] in (3, 4, 5, 6) and len(set(digits)) > 1 and \
        sum(d if i % 2 == 0 else (d * 2 - 9 if d > 4 else d * 2) for i, d in enumerate(digits)) % 10 == 0


def has_key(line):
    return bool(KEYS.search(line)) or any(not FAKE.search(found[2]) for found in TYPED_IN.finditer(line))


def has_personal_data(line):
    emails = [m[1].lower() for m in EMAIL.finditer(line)]
    return any(not re.search(r"(^|\.)example(\.|$)|\.(test|invalid|localhost)$|^users\.noreply\.", e) for e in emails) \
        or bool(SSN.search(line)) or any(is_card(m[0]) for m in CARD.finditer(line))


def scan(files):
    """Two checks, in the form the Test phase saves. A key fails. Personal data is for the reviewer to judge."""
    checks = []
    for name, found, outcome in (("no keys added", has_key, "failed"), ("no personal data added", has_personal_data, "needs a look")):
        where = [f["path"] for f in files if any(found(line) for line in f["added"])]
        unread = [f["path"] for f in files if f["status"] != "D" and f["binary"]]
        checks.append({"name": name, "outcome": outcome if where else "passed",
                       "proof": (f"Possibly in {', '.join(where)}" if where else "Searched every added line")
                       + (f". Couldn't read {', '.join(unread)}" if unread else "")})
    return checks
