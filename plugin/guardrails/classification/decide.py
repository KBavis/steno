"""Turns facts and the reviewer's answers into a rating, using rules.txt. The same input always gives the same rating."""
import re
from pathlib import Path

RATINGS = ("low", "medium", "high")
LOOK = {"low": "nothing special", "medium": "a once-over, before and after", "high": "a review, with the proof"}
GROUPS = ("danger", "raise", "safe", "ask")
FILE = Path(__file__).with_name("rules.txt")


class RuleError(Exception):
    """The rules or the answers can't be used. The message says why."""


def load(text=None):
    """The rules by group: {group: {name: {rating, testing, why}}}."""
    rules = {group: {} for group in GROUPS}
    for number, line in enumerate((text if text is not None else FILE.read_text(encoding="utf-8")).splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = re.split(r"\s{2,}", line.strip())
        if len(parts) != 5 or parts[0] not in GROUPS or parts[2] not in RATINGS or parts[3] not in ("extra testing", "-") or parts[1] in rules[parts[0]]:
            raise RuleError(f"Line {number} of the rules can't be read: {line.strip()}")
        rules[parts[0]][parts[1]] = {"rating": parts[2], "testing": parts[3] != "-", "why": parts[4]}
    return rules


def is_safe(entry, rules):
    return bool(entry["kinds"]) and set(entry["kinds"]) <= set(rules["safe"])


def from_facts(facts, rules):
    """Every rule the files alone set off: (group, name, file, detail)."""
    hits = []
    for entry in facts:
        if is_safe(entry, rules):
            hits += [("safe", kind, entry["file"], "") for kind in entry["kinds"]]
            continue
        for kind in entry["kinds"]:
            group = next((g for g in ("danger", "raise") if kind in rules[g]), None)
            if group:
                hits.append((group, kind, entry["file"], ""))
            elif kind not in rules["safe"]:
                raise RuleError(f"No rule says what to do with '{kind}'.")
        if not any(area["confirmed_by"] for area in entry["areas"]):  # A guess can raise a rating, never lower it.
            hits.append(("raise", "unknown area", entry["file"], ""))
        hits += [("raise", "past incident", entry["file"], f"{area['name']}: {title}") for area in entry["areas"] for title in area["incidents"]]
    return hits


def questions(facts, rules=None):
    """What the reviewer still has to answer. Nothing if every file is safe."""
    rules = rules or load()
    if all(is_safe(entry, rules) for entry in facts):
        return {}
    return {name: rule["why"] for name, rule in rules["ask"].items()}


def decide(facts, answers=None, floor="low", rules=None):
    """The rating, the reasons, and whether it could ever merge alone. 'floor' is the rating it already had: it only goes up.

    Without answers this is a first rating, for a plan."""
    rules = rules or load()
    if not facts:
        raise RuleError("There are no changed files to rate.")
    hits = from_facts(facts, rules)
    if answers is not None:
        asked = questions(facts, rules)
        for name in asked:
            said = answers.get(name) or {}
            if said.get("answer") not in ("yes", "no", "unsure") or len(str(said.get("why", "")).split()) < 3:
                raise RuleError(f"Answer '{name}' with yes, no or unsure, and why: {asked[name]} A yes names the harm and how it would happen. "
                                "A no says what was checked. Unsure says what would settle it.")
            if said["answer"] != "no":
                hits.append(("ask", name, "", f"{said['answer']}. {' '.join(said['why'].split())}"))
    found = [(rules[group][name], name, file, detail) for group, name, file, detail in hits]
    rating = max([floor, *(rule["rating"] for rule, *_ in found)], key=RATINGS.index)
    reasons = {}
    for rule, name, file, detail in sorted(found, key=lambda f: -RATINGS.index(f[0]["rating"])):
        reason = reasons.setdefault((name, detail), {"rule": name, "rating": rule["rating"], "why": rule["why"], "detail": detail, "files": []})
        reason["files"] += [file] if file else []
    if floor == rating != "low" and all(r["rating"] != rating for r in reasons.values()):
        reasons = {"floor": {"rule": "first rating", "rating": floor, "why": "The plan was rated this, and a rating only goes up", "detail": "", "files": []}, **reasons}
    return {"rating": rating, "person": LOOK[rating], "extra_testing": any(rule["testing"] for rule, *_ in found) or rating == "high",
            "could_merge_alone": rating == "low" and all(is_safe(entry, rules) for entry in facts), "reasons": list(reasons.values())}
