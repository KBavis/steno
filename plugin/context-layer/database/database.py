"""One organization's database: a single SQLite file, brought up to date each time it's opened."""
import contextlib
import sqlite3
from pathlib import Path

# One entry per version, oldest first. Never edit one that has shipped: add another.
VERSIONS = [(
    """CREATE TABLE changes (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        started TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')))""",
    """CREATE TABLE change_repositories (
        change_id INTEGER NOT NULL REFERENCES changes(id),
        repository TEXT NOT NULL,
        branch TEXT NOT NULL,
        PRIMARY KEY (repository, branch))""",  # A branch belongs to one change, ever.
    """CREATE TABLE proof (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        change_id INTEGER NOT NULL REFERENCES changes(id),
        phase TEXT NOT NULL,
        result TEXT NOT NULL CHECK (result IN ('passed', 'failed')),
        saved_by TEXT NOT NULL,
        commits TEXT NOT NULL,
        content TEXT NOT NULL,
        saved TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')))""",
    "CREATE INDEX proof_by_change ON proof (change_id, phase, id)",
    # Proof is a history. A correction is a new row, so nothing can be quietly rewritten.
    "CREATE TRIGGER proof_stays BEFORE UPDATE ON proof BEGIN SELECT RAISE(ABORT, 'saved proof is never changed'); END",
    "CREATE TRIGGER proof_kept BEFORE DELETE ON proof BEGIN SELECT RAISE(ABORT, 'saved proof is never deleted'); END",
), (
    # Which files belong to which part of the business, and the worst that could happen there.
    """CREATE TABLE areas (
        name TEXT PRIMARY KEY,
        worst TEXT NOT NULL DEFAULT '',
        relied_on_by TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT '',
        confirmed_by TEXT NOT NULL DEFAULT '')""",
    """CREATE TABLE area_files (
        area TEXT NOT NULL REFERENCES areas(name) ON DELETE CASCADE ON UPDATE CASCADE,
        repository TEXT NOT NULL,
        pattern TEXT NOT NULL,
        PRIMARY KEY (area, repository, pattern))""",
    """CREATE TABLE incidents (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        happened TEXT NOT NULL DEFAULT '',
        cause TEXT NOT NULL DEFAULT '',
        fix TEXT NOT NULL DEFAULT '',
        link TEXT NOT NULL DEFAULT '',
        area TEXT REFERENCES areas(name) ON DELETE SET NULL ON UPDATE CASCADE)""",
), (
    "ALTER TABLE changes ADD COLUMN closed TEXT NOT NULL DEFAULT ''",  # Empty while open, then 'merged' or 'dropped'.
    "ALTER TABLE changes ADD COLUMN needs_you TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE changes ADD COLUMN pull_request INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE change_repositories ADD COLUMN path TEXT NOT NULL DEFAULT ''",
), (
    # History. Titles, links and files only: no descriptions, comments or diffs, which can hold personal data or code.
    """CREATE TABLE projects (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL UNIQUE COLLATE NOCASE,
        goal TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT '',
        link TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT '')""",
    """CREATE TABLE tickets (
        id INTEGER PRIMARY KEY,
        source TEXT NOT NULL,
        key TEXT NOT NULL,
        title TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT '',
        link TEXT NOT NULL DEFAULT '',
        project_id INTEGER REFERENCES projects(id),
        UNIQUE (source, key))""",
    """CREATE TABLE pull_requests (
        id INTEGER PRIMARY KEY,
        repository TEXT NOT NULL,
        number INTEGER NOT NULL,
        title TEXT NOT NULL,
        author TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL CHECK (state IN ('open', 'merged', 'closed')),
        opened TEXT NOT NULL DEFAULT '',
        merged TEXT NOT NULL DEFAULT '',
        updated TEXT NOT NULL DEFAULT '',
        link TEXT NOT NULL DEFAULT '',
        branch TEXT NOT NULL DEFAULT '',
        commit_id TEXT NOT NULL DEFAULT '',
        UNIQUE (repository, number))""",
    """CREATE TABLE changed_files (
        pull_request_id INTEGER NOT NULL REFERENCES pull_requests(id) ON DELETE CASCADE,
        path TEXT NOT NULL,
        added INTEGER NOT NULL DEFAULT 0,
        removed INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (pull_request_id, path))""",
    "CREATE INDEX changed_files_by_path ON changed_files (path)",
    """CREATE TABLE ticket_links (
        pull_request_id INTEGER NOT NULL REFERENCES pull_requests(id) ON DELETE CASCADE,
        ticket_id INTEGER NOT NULL REFERENCES tickets(id),
        found_in TEXT NOT NULL,
        confirmed_by TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (pull_request_id, ticket_id))""",
    """CREATE TABLE decisions (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        why TEXT NOT NULL DEFAULT '',
        happened TEXT NOT NULL DEFAULT '',
        link TEXT NOT NULL DEFAULT '',
        project_id INTEGER REFERENCES projects(id))""",
    "ALTER TABLE changes ADD COLUMN ticket_id INTEGER REFERENCES tickets(id)",
)]


class DatabaseError(Exception):
    """The database can't be used as it is. The message says why."""


class Database:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.link = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.link.row_factory = sqlite3.Row
        try:
            self.link.execute("PRAGMA foreign_keys = ON")
            self.update()
        except BaseException:
            self.link.close()
            raise

    def update(self):
        if self.link.execute("PRAGMA user_version").fetchone()[0] == len(VERSIONS):
            return
        with self.writing():
            version = self.link.execute("PRAGMA user_version").fetchone()[0]
            if version > len(VERSIONS):
                raise DatabaseError("This database was made by a newer Steno. Update Steno first.")
            for statements in VERSIONS[version:]:
                for statement in statements:
                    self.link.execute(statement)
            self.link.execute(f"PRAGMA user_version = {len(VERSIONS)}")

    @contextlib.contextmanager
    def writing(self):
        """All of it is saved, or none of it. Others wait their turn."""
        self.link.execute("BEGIN IMMEDIATE")
        try:
            yield self.link
        except BaseException:
            self.link.execute("ROLLBACK")
            raise
        self.link.execute("COMMIT")

    def rows(self, query, *values):
        return self.link.execute(query, values).fetchall()

    def close(self):
        self.link.close()
