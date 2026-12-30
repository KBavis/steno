"""The three tools for what happened before: 'sync', 'history' and 'remember'."""
import os

from change import Settings, home_for, name_of, top  # guardrails/gates, which server.py puts on the path
from database import Database
from github import SyncError, sync as sync_github
from history import FIELDS, HistoryError, remember, search
from store import StoreError

TEXT = {"type": "string"}
TOOLS = [
    {"name": "sync", "description": "Copy new pull requests and issues of one GitHub repository into Steno's history, with the person's own 'gh' sign-in. "
     "Only titles, links and file names are kept.", "inputSchema": {"type": "object", "additionalProperties": False, "required": ["repo"], "properties": {
         "repo": {**TEXT, "description": "Full path of a local copy, or owner/name"},
         "limit": {"type": "integer", "description": "How many of the newest to read. 300 if not given"},
         "again": {"type": "boolean", "description": "Read everything once more, such as after changing how tickets are linked"}}}},
    {"name": "history", "description": "Search projects, tickets, pull requests, incidents, decisions and the area map. Every word must match, so search one or two at a time. "
     "With 'file', the pull requests that changed it.", "annotations": {"readOnlyHint": True},
     "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
         "query": TEXT, "kind": {"enum": ["project", "ticket", "pull request", "incident", "decision", "area"]}, "file": TEXT, "project": TEXT, "limit": {"type": "integer"}}}},
    {"name": "remember", "description": "Add or update one thing in Steno's history or its area map. A repeat with the same name, title or key updates it. Never include personal data. Fields: "
     + "; ".join(f"{kind}: {', '.join(fields)}" for kind, fields in FIELDS.items()) + ". A link ties a pull request to a ticket.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["kind"], "properties": {
         "kind": {"enum": list(FIELDS)}, **{f: TEXT for fields in FIELDS.values() for f in fields if f not in ("number", "files", "confirmed_by", "source", "worst")},
         "number": {"type": "integer", "description": "Of the pull request"},
         "source": {**TEXT, "description": "For a ticket: the tool, such as fizzy, or 'github:owner/name'. Otherwise where you found it"},
         "worst": {**TEXT, "description": "The worst that could realistically happen in this area"},
         "files": {"type": "array", "items": TEXT, "description": "For an area, all its files: 'owner/name: folder/' or 'owner/name: *.ext'"},
         "confirmed_by": {**TEXT, "description": "Only when a person checked it. They're asked to approve"}}}},
]


def database():
    home = home_for(top(os.getcwd()))
    if not home:
        raise StoreError("Set STENO_ORG_DIR, or work from a repository.")
    return Database(home / "steno.db")


def sync(repo, limit=300, again=False):
    clone = top(repo) if os.path.isabs(repo) else None
    if os.path.isabs(repo) and not clone:
        raise StoreError(f"'{repo}' isn't a git repository.")
    settings = Settings()
    source = (settings.every("tickets-from") or ["github"])[0].split(";")[0].lower()
    return sync_github(database(), name_of(clone) if clone else repo, clone, limit, source == "github", settings.every("ticket-pattern"), again)


def history(**given):
    return search(database(), **given)


def guarded(call):
    def run(**given):
        try:
            return call(**given)
        except (SyncError, HistoryError) as error:
            raise StoreError(str(error))
    return run


CALLS = {"sync": guarded(sync), "history": guarded(history), "remember": guarded(lambda **given: remember(database(), **given))}
