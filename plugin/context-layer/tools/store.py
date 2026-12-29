"""What Steno knows about one organization, kept as plain Markdown files."""
import contextlib
import datetime
import os
import re
import tempfile
import time
from pathlib import Path

PILLARS = ("domain", "architecture", "rules", "history")
KINDS = ("project", "decision", "incident", "change")
PAGES = ("summary", "settings")
HEADER = ("id", "title", "pillar", "status", "source", "updated")


class StoreError(Exception):
    """A mistake the caller can fix. The message says how."""


def one_line(value):
    return " ".join(str(value or "").split())


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60].strip("-")
    if not slug:
        raise StoreError("The title needs at least one letter or number.")
    return slug


def parse(text):
    """Split a page into its header fields and its body."""
    match = re.match(r"---\n(.*?)\n---(?:\n|$)", text, re.S)
    if not match:
        return {}, text.strip()
    fields = (line.split(":", 1) for line in match[1].splitlines() if ":" in line)
    return {k.strip(): v.strip() for k, v in fields}, text[match.end():].strip()


def sections(body):
    """Split a body into [heading, text] pairs. Text before the first heading has None."""
    parts, fenced = [[None, []]], False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if line.startswith("## ") and not fenced:
            parts.append([line[3:].strip(), []])
        else:
            parts[-1][1].append(line)
    return [[heading, "\n".join(lines).strip()] for heading, lines in parts]


def section_key(heading):
    return re.sub(r"^\d+\.\s*", "", heading or "").strip().lower()


def set_section(body, name, text, append):
    """Change one section and leave the others exactly as they are."""
    if len(sections(text)) > 1:
        raise StoreError("Text for one section can't contain '## ' headings. Use '###'.")
    parts = sections(body)
    found = [p for p in parts if p[0] and section_key(p[0]) == section_key(name)]
    if found:
        # New table rows go right under the table, or they wouldn't be part of it.
        gap = "\n" if text.startswith("|") and found[0][1].endswith("|") else "\n\n"
        found[0][1] = f"{found[0][1]}{gap}{text}".strip() if append else text
    else:
        parts.append([name, text])
    return "\n\n".join(f"## {h}\n\n{t}".strip() if h else t for h, t in parts if h or t)


class Store:
    def __init__(self, folder):
        if not folder:
            raise StoreError("Set STENO_ORG_DIR to the organization's private folder.")
        self.root = Path(folder).expanduser().resolve()
        if not self.root.is_dir():
            raise StoreError("The folder in STENO_ORG_DIR doesn't exist. Create it first.")
        for parent in (self.root, *self.root.parents):
            if (parent / "plugin/context-layer/tools/store.py").exists():
                raise StoreError("STENO_ORG_DIR is inside the Steno repository. Move it outside.")

    # Files

    @contextlib.contextmanager
    def lock(self):
        """Let one writer in at a time, since several agents share the folder."""
        path, deadline = self.root / ".steno-lock", time.monotonic() + 10
        while True:
            try:
                path.mkdir()
                break
            except FileExistsError:
                if time.monotonic() > deadline:
                    raise StoreError("Another write is in progress. If none is, delete .steno-lock.")
                time.sleep(0.05)
        try:
            yield
        finally:
            path.rmdir()

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temp = tempfile.mkstemp(dir=path.parent, prefix=".steno-")
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as file:
            file.write(text.rstrip() + "\n")
        os.replace(temp, path)

    def load(self, path):
        header, body = parse(path.read_text(encoding="utf-8", errors="replace"))
        place = path.relative_to(self.root).with_suffix("")
        header.setdefault("id", place.as_posix())
        header.setdefault("title", place.name)
        header["pillar"] = place.parts[0]
        # A page without a source is a guess, whatever its header says.
        confirmed = header.get("status") == "confirmed" and header.get("source")
        header["status"] = "confirmed" if confirmed else "guess"
        in_project = place.parts[:2] == ("history", "projects") and len(place.parts) > 3
        return {"path": path, "header": header, "body": body,
                "project": place.parts[2] if in_project else None}

    def entries(self):
        for pillar in PILLARS:
            for path in sorted((self.root / pillar).rglob("*.md")):
                # Hidden files, and the proof saved beside a change record, aren't entries.
                folders = path.relative_to(self.root).parts
                if not any(p.startswith(".") or p.endswith(".evidence") for p in folders):
                    yield self.load(path)

    def find(self, entry_id):
        found = [e for e in self.entries() if e["header"]["id"] == entry_id]
        if not found:
            raise StoreError(f"No entry has the id '{entry_id}'. Use search to find it.")
        if len(found) > 1:
            raise StoreError(f"{len(found)} files share the id '{entry_id}'. Give each its own.")
        return found[0]

    def save(self, entry, by):
        header = entry["header"]
        header["updated"] = f"{datetime.date.today()} by {one_line(by) or 'an agent'}"
        keys = [*HEADER, *(k for k in header if k not in HEADER)]
        lines = [f"{k}: {one_line(header.get(k))}".rstrip() for k in keys]
        self.write(entry["path"], "---\n" + "\n".join(lines) + "\n---\n\n" + entry["body"])

    # The five tools

    def search(self, query="", pillar=None, project=None, status=None, limit=10):
        words, hits = query.lower().split(), []
        for entry in self.entries():
            header = entry["header"]
            if (pillar and header["pillar"] != pillar) or (project and entry["project"] != project):
                continue
            if status and header["status"] != status:
                continue
            title, text = f"{header['id']} {header['title']}".lower(), entry["body"].lower()
            if not all(w in title or w in text for w in words):
                continue
            lines = [n for n in entry["body"].splitlines() if n.strip() and not n.startswith("#")]
            match = [n for n in lines if any(w in n.lower() for w in words)]
            result = {k: header.get(k, "") for k in ("id", "title", "status", "source", "updated")}
            result["project"] = entry["project"]
            result["excerpt"] = (match or lines or [""])[0].strip()[:200]
            hits.append((-sum(w in title for w in words), header["id"], result))
        hits.sort(key=lambda hit: hit[:2])
        return {"total": len(hits), "results": [h[2] for h in hits[:max(1, min(int(limit), 50))]]}

    def read(self, id):
        if id in PAGES:
            path = self.root / f"{id}.md"
            if not path.exists():
                raise StoreError(f"There is no {id} page yet. Onboarding creates it.")
            return {"id": id, "body": path.read_text(encoding="utf-8")}
        entry = self.find(id)
        result = {**entry["header"], "project": entry["project"], "file": str(entry["path"]),
                  "body": entry["body"]}
        if entry["path"].name == "overview.md" and entry["project"]:
            result["entries"] = [e for e in self.search(project=entry["project"], limit=50)["results"]
                                 if e["id"] != id]
        return result

    def record(self, body, id=None, title=None, pillar=None, kind=None, project=None,
               source=None, by=None, section=None, append=False):
        if append and not section:
            raise StoreError("append needs a section.")
        # The store writes the header itself, so drop one copied from a template.
        fields, rest = parse(body)
        body = rest if "id" in fields else body.strip()
        with self.lock():
            if id in PAGES:
                path = self.root / f"{id}.md"
                if section:
                    old = path.read_text(encoding="utf-8") if path.exists() else ""
                    body = set_section(old, section, body, append)
                self.write(path, body)
                return {"id": id}
            entry = self.find(id) if id else self.new_entry(title, pillar, kind, project)
            header = entry["header"]
            header["title"] = one_line(title) or header["title"]
            if source is not None:
                header["source"] = one_line(source)
            # Changed text hasn't been checked by a person yet.
            header["status"] = "guess"
            entry["body"] = (set_section(entry["body"], section, body, append)
                             if section else body)
            self.save(entry, by)
        return {"id": header["id"], "status": "guess",
                "file": entry["path"].relative_to(self.root).as_posix()}

    def new_entry(self, title, pillar, kind, project):
        if not title or pillar not in PILLARS:
            raise StoreError(f"A new entry needs a title and a pillar: {', '.join(PILLARS)}.")
        if (pillar == "history") != (kind in KINDS):
            raise StoreError(f"History entries, and only those, need a kind: {', '.join(KINDS)}.")
        slug = slugify(title)
        folder = self.root / pillar
        if project:
            if kind not in ("decision", "change"):
                raise StoreError("Only a decision or a change can belong to a project.")
            folder = folder / "projects" / slugify(project)
            if not (folder / "overview.md").exists():
                raise StoreError(f"There is no project '{project}'. Record the project first.")
        if kind == "change":
            slug = f"{datetime.date.today()}-{slug}"
        if kind == "project":
            path = folder / "projects" / slug / "overview.md"
        else:
            path = (folder / f"{kind}s" if kind else folder) / f"{slug}.md"
        entry_id = f"{pillar}/{slug}"
        if path.exists() or any(e["header"]["id"] == entry_id for e in self.entries()):
            raise StoreError(f"'{entry_id}' already exists. Pass its id to update it, "
                             "or use a different title.")
        header = {"id": entry_id, "title": one_line(title), "pillar": pillar}
        return {"path": path, "header": header, "body": ""}

    def confirm(self, id=None, by=None, ids=None):
        if not one_line(by):
            raise StoreError("Say which person checked it.")
        if not isinstance(ids or [], list):
            raise StoreError("ids must be a list.")
        wanted = list(dict.fromkeys([*([id] if id else []), *(ids or [])]))
        if not wanted:
            raise StoreError("Say which entry: id, or ids for several.")
        with self.lock():
            # Find every entry before changing any, so one wrong id confirms nothing.
            entries, problems = [], []
            for entry_id in wanted:
                try:
                    entries.append(self.find(entry_id))
                except StoreError as error:
                    problems.append(str(error))
            if problems:
                raise StoreError("Nothing was confirmed. " + " ".join(problems))
            for entry in entries:
                # The person who confirms a fact counts as its source if it had none.
                entry["header"]["source"] = entry["header"].get("source") or one_line(by)
                entry["header"]["status"] = "confirmed"
                self.save(entry, by)
        return {"status": "confirmed", "ids": wanted}

    def gaps(self, action="list", missing=None, part=None, who=None, gap=None, entry=None):
        path = self.root / "gaps.md"
        with self.lock():
            text = path.read_text(encoding="utf-8") if path.exists() else "# Gaps\n"
            rows = re.findall(r"^- \[([ x])\] (G\d+): (.*)$", text, re.M)
            if action == "add":
                if not one_line(missing):
                    raise StoreError("Say what is missing.")
                gap = f"G{max([int(r[1][1:]) for r in rows], default=0) + 1}"
                line = f"- [ ] {gap}: {one_line(missing)} (part: {one_line(part) or 'unknown'}; "
                self.write(path, f"{text.rstrip()}\n{line}ask: {one_line(who) or 'unknown'})")
                return {"gap": gap}
            if action == "close":
                if gap not in [r[1] for r in rows if r[0] == " "]:
                    raise StoreError(f"There is no open gap '{gap}'.")
                if entry not in PAGES or not (self.root / f"{entry}.md").exists():
                    self.find(entry)
                self.write(path, re.sub(rf"^- \[ \] ({gap}: .*)$",
                                        lambda m: f"- [x] {m[1]} Filled by {entry}", text, flags=re.M))
                return {"gap": gap, "filled_by": entry}
        if action != "list":
            raise StoreError("The action is list, add, or close.")
        return {"open": [{"gap": r[1], "missing": r[2]} for r in rows if r[0] == " "]}
