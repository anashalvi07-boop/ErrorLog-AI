"""Persistent error records for ErrorLog AI."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import os
import json
import sqlite3

DEFAULT_DB = Path(os.environ.get("ERRORLOG_DB_PATH", str(Path(__file__).parent / "data" / "errors.sqlite3")))
STATUSES = ("Open", "Investigating", "Resolved")
AI_STATUSES = ("Pending", "Success", "Failed")


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connection(path=DEFAULT_DB):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize(path=DEFAULT_DB):
    with connection(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS errors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            technology TEXT NOT NULL,
            category TEXT NOT NULL,
            severity INTEGER NOT NULL CHECK(severity BETWEEN 1 AND 5),
            status TEXT NOT NULL CHECK(status IN ('Open','Investigating','Resolved')),
            error_message TEXT NOT NULL DEFAULT '',
            attempted_solution TEXT NOT NULL DEFAULT '',
            final_solution TEXT NOT NULL DEFAULT '',
            ai_summary TEXT,
            ai_root_cause TEXT,
            ai_solution_steps TEXT,
            ai_prevention_tips TEXT,
            ai_learning TEXT,
            ai_analysis_status TEXT NOT NULL DEFAULT 'Pending'
                CHECK(ai_analysis_status IN ('Pending','Success','Failed')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            resolved_at TEXT
        )""")


def add_error(*, title, description, technology, category, severity,
              status="Open", error_message="", attempted_solution="",
              final_solution="", path=DEFAULT_DB):
    if not all(isinstance(x, str) and x.strip() for x in
               (title, description, technology, category)):
        raise ValueError("Title, description, technology and category are required.")
    if severity not in range(1, 6) or isinstance(severity, bool):
        raise ValueError("Severity must be between 1 and 5.")
    if status not in STATUSES:
        raise ValueError("Invalid status.")
    if status == "Resolved" and not final_solution.strip():
        raise ValueError("A resolved error needs a final solution.")
    now = utc_now()
    with connection(path) as db:
        cursor = db.execute("""INSERT INTO errors
            (title, description, technology, category, severity, status,
             error_message, attempted_solution, final_solution, created_at,
             updated_at, resolved_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (title.strip(), description.strip(), technology.strip(), category.strip(),
             int(severity), status, error_message, attempted_solution, final_solution,
             now, now, now if status == "Resolved" else None))
        return cursor.lastrowid


def get_error(error_id, path=DEFAULT_DB):
    with connection(path) as db:
        row = db.execute("SELECT * FROM errors WHERE id = ?", (error_id,)).fetchone()
        return dict(row) if row else None


def list_errors(*, search="", status=None, severity=None, technology=None,
                category=None, sort="Newest", path=DEFAULT_DB):
    clauses, params = [], []
    if search.strip():
        clauses.append("(title LIKE ? OR description LIKE ? OR error_message LIKE ?)")
        params.extend(["%" + search.strip() + "%"] * 3)
    for column, value in (("status", status), ("severity", severity),
                          ("technology", technology), ("category", category)):
        if value is not None:
            clauses.append(column + " = ?")
            params.append(value)
    order = {"Newest": "created_at DESC, id DESC", "Oldest": "created_at ASC, id ASC",
             "Severity": "severity DESC, created_at DESC, id DESC"}
    if sort not in order:
        raise ValueError("Invalid sort order.")
    query = "SELECT * FROM errors"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY " + order[sort]
    with connection(path) as db:
        return [dict(row) for row in db.execute(query, params)]


def update_resolution(error_id, *, status, attempted_solution, final_solution,
                      path=DEFAULT_DB):
    if status not in STATUSES:
        raise ValueError("Invalid status.")
    if status == "Resolved" and not final_solution.strip():
        raise ValueError("A resolved error needs a final solution.")
    now = utc_now()
    with connection(path) as db:
        current = db.execute("SELECT status, resolved_at FROM errors WHERE id = ?",
                             (error_id,)).fetchone()
        if not current:
            raise ValueError("Error not found.")
        resolved = (current["resolved_at"] or now) if status == "Resolved" else None
        db.execute("""UPDATE errors SET status=?, attempted_solution=?, final_solution=?,
                      updated_at=?, resolved_at=? WHERE id=?""",
                   (status, attempted_solution, final_solution, now, resolved, error_id))


def save_analysis(error_id, analysis=None, status="Failed", path=DEFAULT_DB):
    if status not in AI_STATUSES:
        raise ValueError("Invalid analysis status.")
    if status == "Success":
        if not isinstance(analysis, dict):
            raise ValueError("Analysis is required.")
        for key in ("summary", "root_cause", "learning"):
            if not isinstance(analysis.get(key), str) or not analysis[key].strip():
                raise ValueError("Invalid analysis text.")
        for key in ("solution_steps", "prevention_tips"):
            if not isinstance(analysis.get(key), list) or not analysis[key] or not all(
                    isinstance(item, str) and item.strip() for item in analysis[key]):
                raise ValueError("Invalid analysis list.")
    analysis = analysis or {}
    with connection(path) as db:
        cursor = db.execute("""UPDATE errors SET ai_summary=?, ai_root_cause=?,
            ai_solution_steps=?, ai_prevention_tips=?, ai_learning=?,
            ai_analysis_status=?, updated_at=? WHERE id=?""",
            (analysis.get("summary"), analysis.get("root_cause"),
             json.dumps(analysis.get("solution_steps", [])),
             json.dumps(analysis.get("prevention_tips", [])), analysis.get("learning"),
             status, utc_now(), error_id))
        if not cursor.rowcount:
            raise ValueError("Error not found.")
