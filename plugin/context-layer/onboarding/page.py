"""The setup page: a small web page on the person's own computer, for onboarding and for looking things up later.

It answers only this computer, and only with the key in the link it prints. It saves through flow.py, so the same rules hold.
"""
import getpass
import json
import platform
import re
import secrets
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import flow as f

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[1]
UI = PLUGIN / "ui"  # Built from ui/ at the top of the repository
KINDS = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".woff2": "font/woff2", ".txt": "text/plain"}
sys.path += [str(PLUGIN / part) for part in ("guardrails/phases", "guardrails/classification", "context-layer/database", "context-layer/history")]


def known(folder):
    """The lists on the page, read from the database. Nothing here can be edited."""
    if not (folder / "gates/steno.db").is_file():
        return {}
    import phases
    from database import Database
    from history import search

    db = Database(folder / "gates/steno.db")
    try:
        rows = search(db, limit=200)["results"]
        lists = {kind: [r for r in rows if r["kind"] == kind] for kind in ("project", "ticket", "pull request", "incident", "decision", "area")}
        changes = []
        for row in db.rows("SELECT id, title, closed, needs_you FROM changes ORDER BY id DESC LIMIT 100"):
            last = db.rows("SELECT phase, result, commits FROM proof WHERE change_id = ? ORDER BY id DESC LIMIT 1", row["id"])
            now = phases.current(db, row["id"], json.loads(last[0]["commits"])) if last and not row["closed"] else None
            changes.append({"kind": "change", "id": row["id"], "title": row["title"], "phase": row["closed"] or now or "Request", "needs_you": row["needs_you"]})
        return {"change": changes, **lists}
    finally:
        db.close()


def state(folder):
    flow = f.load_flow()
    saved = f.load_state(folder, flow)
    question, asked = f.next_question(flow, saved), f.ordered(flow)
    left = [q for q in asked if q["kind"] not in ("find", "step") and q["id"] not in saved["answers"]]
    settings, _ = f.outcome(flow, saved)
    steps = []
    for section in (s for s in flow["sections"] if s["when"] == "start"):
        mine = [q for q in asked if q["section"] == section["id"]]
        open_ = [q for q in mine if (f.missing(flow, saved) if q["kind"] == "find" else q["id"] not in saved["answers"])]
        if mine:
            steps.append({"title": section["title"], "state": "done" if not open_ else "now" if question in mine else "left", "of": len(mine), "left": len(open_)})
    gaps = folder / "gaps.md"
    return {
        "steps": steps, "questions_left": len(left), "gaps": gaps.read_text(encoding="utf-8").count("- [ ]") if gaps.exists() else 0,
        "turn": f.turn(flow, saved), "stopped": bool(f.stopped(flow, saved["answers"])), "question": f.describe(question, flow, saved) if question else None,
        "suggestion": saved.get("suggestions", {}).get(question["id"]) if question else None, "correction": saved.get("notes", {}).get(question["id"]) if question else None,
        "answers": [{"id": q["id"], "question": f.describe(q, flow, saved), "ask": q["ask"], "by": a["by"], "on": a["on"], "said": "; ".join([*(o["label"] for o in f.picked(q, a["choices"])), *([a["text"]] if a["text"] else [])]) or "I don't know"}
                    for q in flow["questions"] for a in [saved["answers"].get(q["id"])] if a and q["kind"] != "step"],
        "systems": [{"name": s["name"], "repos": s["repos"], "connections": s.get("connections", []), "found": settings[i]} for i, s in saved["systems"].items()], "lists": known(folder)}


def who():
    """Each answer keeps who gave it. The page runs on one person's computer, so their git name will do."""
    try:
        name = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True, timeout=5).stdout.strip()
        return name or getpass.getuser()
    except (OSError, KeyError, ImportError, subprocess.SubprocessError):
        return "the person at this computer"


def split(text):
    """The items of an answer with one field each. The page splits them the same way, in Rows.tsx."""
    return [part.strip() for part in re.split(r"[\n,;]+|\s+(?=https?://|git@|ssh://)", text) if part.strip()]


def check_links(folder, given, choices, text):
    """Each new link has to fit the chosen host. What was saved before may stay as it is, such as a note from Claude."""
    flow = f.load_flow()
    question = next((q for q in flow["questions"] if q["id"] == given["id"]), {})
    saved = f.load_state(folder, flow)
    before = {part for kept in ("answers", "earlier") for part in split((saved[kept].get(given["id"]) or {}).get("text", ""))}
    for option in f.picked(question, choices):
        for part in split(text) if option.get("link") else []:
            if part not in before and not re.fullmatch(option["link"], part):
                raise f.FlowError(f"{part}: {option['link_help']}")


def handler(folder, key):
    person = who()

    class Page(BaseHTTPRequestHandler):
        def reply(self, code, body, kind="application/json"):
            body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            for name, value in (("Content-Type", f"{kind}; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer"),
                                ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy", "default-src 'none'; style-src 'self'; script-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            """Only this computer, by its own name, and only with the key. Another website can't guess it."""
            here = self.headers.get("Host", "") in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")
            return here and secrets.compare_digest(self.headers.get("X-Steno-Key", "").encode(), key.encode())

        def do_GET(self):
            if self.path == "/api/state":
                return self.answer(lambda: state(folder))
            files = {f"/{file.name}": file for file in UI.iterdir() if file.suffix in KINDS}  # Only these, whatever the path says.
            file = files.get("/index.html" if self.path == "/" else self.path)
            if not file:
                return self.reply(404, {"error": "Nothing here"})
            self.reply(200, file.read_bytes(), KINDS[file.suffix])

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if size > 100_000:
                return self.reply(413, {"error": "That's too long"})
            given = self.rfile.read(size)
            if self.path not in ("/api/answer", "/api/correct"):
                return self.reply(404, {"error": "Nothing here"})
            self.answer(lambda: self.save(json.loads(given)))

        def save(self, given):
            choices, text = [str(c) for c in given.get("choices", [])], str(given.get("text", ""))
            if any(c.startswith("-") for c in [str(given["id"]), *choices]):
                raise f.FlowError("That isn't a choice")
            if self.path == "/api/answer":
                check_links(folder, given, choices, text)
            f.run([self.path[5:], str(given["id"]), *choices, f"--text={text}", f"--by={person}"], page=True)
            return state(folder)

        def answer(self, work):
            if not self.allowed():
                return self.reply(403, {"error": "Open the link Claude gave you again. This one is old or incomplete."})
            try:
                self.reply(200, work())
            except (f.FlowError, ValueError, KeyError) as error:
                self.reply(400, {"error": str(error)})
            except Exception as error:  # The page has to say something, whatever broke.
                self.reply(500, {"error": f"{type(error).__name__}: {error}"})

        def log_message(self, *args):
            pass
    return Page


def open_browser(link):
    """The link is printed too, so it's fine if this doesn't work."""
    try:
        if "microsoft" in platform.release().lower():  # WSL, where the browser is on the Windows side
            subprocess.run(["powershell.exe", "-NoProfile", "-Command", f"Start-Process '{link}'"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        else:
            webbrowser.open(link)
    except (OSError, subprocess.SubprocessError, webbrowser.Error):
        pass


def serve(folder, port=0, show=True):
    key = secrets.token_urlsafe(24)
    server = ThreadingHTTPServer(("127.0.0.1", port), handler(folder, key))
    link = f"http://127.0.0.1:{server.server_port}/#{key}"  # After the #, so it's never sent or logged.
    print(f"The setup page is open at {link}\nIt works only on this computer, until this command stops.", flush=True)
    if show:
        threading.Thread(target=open_browser, args=(link,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return "The setup page is closed."
