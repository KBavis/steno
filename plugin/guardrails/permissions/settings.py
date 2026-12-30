"""Reads the limits from the organization's settings.md. Anything missing gets the careful reading."""
import os
import re
from pathlib import Path


class Settings:
    def __init__(self):
        raw = os.environ.get("STENO_ORG_DIR")
        self.folder = Path(raw).expanduser().resolve() if raw else None
        self.parts = [{}]  # the organization, then each system
        try:
            text = (self.folder / "settings.md").read_text(encoding="utf-8") if raw else ""
        except (OSError, UnicodeDecodeError):
            text = ""
        for line in text.splitlines():
            if line.startswith("## "):
                self.parts.append({})
            found = re.match(r"-\s+\*\*([\w-]+):\*\*\s*(.*)", line)
            if found:
                self.parts[-1].setdefault(found[1], []).append(found[2].strip())

    def every(self, name):
        """All the values of a list setting, from the organization and every system."""
        values = [v.strip().strip("`") for part in self.parts for line in part.get(name, [])
                  for v in line.split(";")]
        return [v for v in values if v and v.lower() not in ("none", "unknown")]

    def for_repo(self, name, repo):
        """All the values of a list setting, from every system that has this repo."""
        repo, found = tidy(repo), []
        for part in self.parts[1:]:
            if any(same(repo, tidy(r)) for line in part.get("repos", []) for r in line.split(",")):
                found += [v.strip().strip("`") for line in part.get(name, []) for v in line.split(";")]
        return [v for v in found if v and v.lower() not in ("none", "unknown")]

    def may_merge(self, repo):
        """True only if every system that has this repo says yes."""
        repo = tidy(repo)
        systems = [p for p in self.parts[1:] if any(same(repo, tidy(r)) for line in p.get("repos", [])
                                                    for r in line.split(","))]
        answers = [a.lower() for p in systems for a in p.get("agents-may-merge", ["no"])]
        return bool(repo and answers) and set(answers) == {"yes"}


def tidy(repo):
    repo = re.sub(r"\.git$", "", (repo or "").strip().strip("`/").lower())
    return "/".join(re.split(r"[/:]", repo)[-2:])


def same(one, other):
    """Compares owner/name, or only the name when either has no owner."""
    if "/" in one and "/" in other:
        return one == other
    return bool(other) and one.split("/")[-1] == other.split("/")[-1]
