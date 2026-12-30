"""What happened before, and why: projects, tickets, pull requests, incidents, decisions, and the area map.

A script finds exact matches here, such as the same file or a ticket's number. Finding things that are only alike is Claude's job.
"""
import json
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
KEYS = (r"#(\d+)\b", r"\b([A-Z][A-Z0-9]+-\d+)\b")
FIELDS = {
    "project": ("name", "goal", "status", "link", "source"),
    "ticket": ("source", "key", "title", "status", "link", "project"),
    "incident": ("title", "happened", "cause", "fix", "link", "area"),
    "decision": ("title", "why", "happened", "link", "project"),
    "area": ("name", "worst", "relied_on_by", "source", "files", "confirmed_by"),
    "link": ("repository", "number", "source", "key", "confirmed_by"),
}
NEEDED = {"project": ("name",), "ticket": ("source", "key"), "incident": ("title",), "decision": ("title",), "area": ("name",),
          "link": ("repository", "number", "source", "key")}
SAME = {"project": ("projects", ("name",)), "ticket": ("tickets", ("source", "key")), "incident": ("incidents", ("title",)),
        "decision": ("decisions", ("title",)), "area": ("areas", ("name",))}


class HistoryError(Exception):
    """A mistake the caller can fix. The message says how."""


def clean(text):
    """One line, without email addresses."""
    return EMAIL.sub("[email]", " ".join(str(text or "").split()))


def upsert(link, table, same, values):
    """Add a row, or change only the given columns of the one that's there. Gives its row number."""
    where, keys = " AND ".join(f"{k} = ?" for k in same), [values[k] for k in same]
    row = link.execute(f"SELECT rowid FROM {table} WHERE {where}", keys).fetchone()
    if not row:
        return link.execute(f"INSERT INTO {table} ({', '.join(values)}) VALUES ({', '.join('?' * len(values))})", list(values.values())).lastrowid
    rest = {k: v for k, v in values.items() if k not in same}
    if rest:
        link.execute(f"UPDATE {table} SET {', '.join(f'{k} = ?' for k in rest)} WHERE rowid = ?", [*rest.values(), row[0]])
    return row[0]


def one(link, table, column, value, what):
    row = link.execute(f"SELECT rowid FROM {table} WHERE {column} = ?", (value,)).fetchone()
    if not row:
        raise HistoryError(f"There is no {what} called '{value}'. Remember it first.")
    return row[0]


def remember(db, kind, **given):
    """Add one thing, or update the one with the same name, title or key. Fields that aren't given stay as they were."""
    if kind not in FIELDS:
        raise HistoryError(f"The kind is one of: {', '.join(FIELDS)}.")
    wrong = [k for k in given if k not in FIELDS[kind]]
    left = [k for k in NEEDED[kind] if not given.get(k)]
    if wrong or left:
        raise HistoryError(f"A {kind} " + " and ".join([f"needs {', '.join(left)}"] * bool(left) + [f"has no {', '.join(wrong)}"] * bool(wrong)) + ".")
    files = given.pop("files", None)
    values = {k: v if k == "number" else clean(v) for k, v in given.items()}
    with db.writing() as link:
        if kind == "link":
            pull = link.execute("SELECT id FROM pull_requests WHERE repository = ? AND number = ?", (values["repository"], values["number"])).fetchone()
            if not pull:
                raise HistoryError(f"Pull request {values['number']} of {values['repository']} isn't here. Use 'sync' first.")
            ticket = upsert(link, "tickets", ("source", "key"), {"source": values["source"], "key": values["key"]})
            by = values.get("confirmed_by", "")
            upsert(link, "ticket_links", ("pull_request_id", "ticket_id"),
                   {"pull_request_id": pull[0], "ticket_id": ticket, "found_in": "a person" if by else "a guess by Claude", "confirmed_by": by})
            return {"linked": values["key"], "to": values["number"]}
        if "project" in values:
            name = values.pop("project")
            values["project_id"] = one(link, "projects", "name", name, "project") if name else None
        if values.get("area"):
            one(link, "areas", "name", values["area"], "area")
        elif "area" in values:
            values["area"] = None
        if kind == "area" and "confirmed_by" not in values:
            values["confirmed_by"] = ""  # Changed since a person checked it.
        table, same = SAME[kind]
        upsert(link, table, same, values)
        if files is not None:
            link.execute("DELETE FROM area_files WHERE area = ?", (values["name"],))
            for file in files:
                repository, colon, pattern = file.partition(": ")
                if not colon or not pattern.strip():
                    raise HistoryError(f"Write '{file}' as 'owner/name: folder/' or 'owner/name: *.ext'.")
                link.execute("INSERT OR IGNORE INTO area_files VALUES (?, ?, ?)", (values["name"], repository.lower(), pattern.strip()))
    return {"remembered": kind, **{k: values[k] for k in same}}


def link_tickets(link, pull, repository, places, patterns=KEYS):
    """Link a pull request to every ticket it names: its own repository's issues, or any other tool's. The first place that names one counts: branch, title, then description.

    A key a person linked stays. Others are found again, so a new way of linking applies to old pull requests too."""
    link.execute("DELETE FROM ticket_links WHERE pull_request_id = ? AND confirmed_by = ''", (pull,))
    for place, text in places.items():
        for pattern in patterns:
            for found in re.finditer(pattern, text or ""):
                key = found[1] if found.groups() else found[0]
                ticket = link.execute("SELECT id FROM tickets WHERE key = ? AND (source = ? OR source NOT LIKE 'github:%')", (key, f"github:{repository}")).fetchone()
                if ticket:  # A number that isn't a known ticket is often a pull request.
                    link.execute("INSERT OR IGNORE INTO ticket_links VALUES (?, ?, ?, '')", (pull, ticket[0], place))


def related(db, files, change=0, limit=10):
    """Exact matches for {repository: [paths]}: earlier and open pull requests, their tickets, and other open changes."""
    pulls, places = {}, [(repository, path) for repository, paths in files.items() for path in paths]
    for repository, path in places:
        for row in db.rows("""SELECT p.*, t.key AS ticket, t.title AS ticket_title, j.name AS project FROM changed_files f JOIN pull_requests p ON p.id = f.pull_request_id
                              LEFT JOIN ticket_links l ON l.pull_request_id = p.id LEFT JOIN tickets t ON t.id = l.ticket_id LEFT JOIN projects j ON j.id = t.project_id
                              WHERE p.repository = ? AND f.path = ? AND p.state != 'closed'""", repository, path):
            pull = pulls.setdefault(row["id"], {**brief(row), "same_files": [], "tickets": [], "projects": []})
            for name, value in (("same_files", path), ("tickets", row["ticket"] and f"{row['ticket']} {row['ticket_title']}".strip()), ("projects", row["project"])):
                if value and value not in pull[name]:
                    pull[name].append(value)
    ranked = sorted(pulls.values(), key=lambda p: (len(p["same_files"]), p["when"]), reverse=True)
    others = [{"change": r["id"], "title": r["title"]} for r in db.rows(
        "SELECT DISTINCT c.id, c.title FROM changes c JOIN proof p ON p.change_id = c.id, json_each(p.content, '$.files') f "
        "WHERE c.closed = '' AND c.id != ? AND p.phase = 'Plan' AND f.value IN (SELECT value FROM json_each(?)) ORDER BY c.id",
        change, as_list(f"{r}: {p}" for r, p in places))]
    return {"open_work": [p for p in ranked if p["state"] == "open"][:limit], "open_changes": others,
            "earlier": [p for p in ranked if p["state"] == "merged"][:limit], "searched": len(db.rows("SELECT 1 FROM pull_requests"))}


def as_list(values):
    return json.dumps(list(values))


def brief(row):
    return {"pull_request": f"{row['repository']}#{row['number']}", "title": row["title"], "state": row["state"], "author": row["author"],
            "when": (row["merged"] or row["opened"])[:10], "link": row["link"], "commit": row["commit_id"]}


def search(db, query="", kind=None, file=None, project=None, limit=20):
    """Everything whose words all match, newest first."""
    words, out = [f"%{w}%" for w in query.split()], []

    def find(name, sql, text, order):
        if kind in (None, name):
            where = " AND ".join([f"({text}) LIKE ?"] * len(words)) or "1"
            out.extend({"kind": name, **{k: r[k] for k in r.keys() if r[k] not in (None, "")}}
                       for r in db.rows(f"SELECT * FROM ({sql}) WHERE {where} ORDER BY {order} LIMIT ?", *words, limit)
                       if not project or str(r["project"] or "").lower() == project.lower())
    if file:
        rows = db.rows("SELECT DISTINCT p.* FROM changed_files f JOIN pull_requests p ON p.id = f.pull_request_id WHERE f.path LIKE ? ORDER BY p.opened DESC LIMIT ?", f"%{file}%", limit)
        return {"results": [{"kind": "pull request", **brief(r)} for r in rows]}
    find("project", "SELECT id, name, goal, status, link, name AS project FROM projects", "name || ' ' || goal", "id DESC")
    find("ticket", "SELECT t.id, t.key, t.title, t.status, t.link, j.name AS project FROM tickets t LEFT JOIN projects j ON j.id = t.project_id", "key || ' ' || title", "id DESC")
    find("pull request", "SELECT p.repository, p.number, p.title, p.state, p.link, p.opened, group_concat(DISTINCT t.key) AS tickets, max(j.name) AS project FROM pull_requests p LEFT JOIN ticket_links l "
         "ON l.pull_request_id = p.id LEFT JOIN tickets t ON t.id = l.ticket_id LEFT JOIN projects j ON j.id = t.project_id GROUP BY p.id", "title || ' ' || number", "opened DESC")
    find("incident", "SELECT id, title, happened, cause, fix, link, area, NULL AS project FROM incidents", "title || ' ' || cause || ' ' || fix || ' ' || coalesce(area, '')", "happened DESC")
    find("decision", "SELECT d.id, d.title, d.why, d.happened, d.link, j.name AS project FROM decisions d LEFT JOIN projects j ON j.id = d.project_id", "title || ' ' || why", "happened DESC")
    find("area", "SELECT a.*, (SELECT group_concat(repository || ': ' || pattern, '; ') FROM area_files WHERE area = a.name) AS files, NULL AS project FROM areas a", "name || ' ' || worst", "name")
    return {"results": out}
