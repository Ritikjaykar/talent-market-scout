import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "talent_market_scout.db"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS research_sessions (id TEXT PRIMARY KEY, thread_id TEXT NOT NULL, status TEXT NOT NULL, request_json TEXT NOT NULL, pending_interrupt_type TEXT, pending_payload_json TEXT, progress_json TEXT NOT NULL, report_id TEXT, error_summary TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, research_id TEXT NOT NULL, report_json TEXT NOT NULL, markdown_content TEXT NOT NULL, created_at TEXT NOT NULL);
        """)


def save_session(session_id, thread_id, status, request, progress=None, pending=None, report_id=None, error=None):
    now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO research_sessions VALUES (?,?,?,?,?,?,?,?,?,?,?)", (session_id, thread_id, status, json.dumps(request), pending.get("type") if pending else None, json.dumps(pending) if pending else None, json.dumps(progress or {}), report_id, error, now, now))


def get_session(session_id):
    with connect() as db:
        row = db.execute("SELECT * FROM research_sessions WHERE id=?", (session_id,)).fetchone()
    if not row: return None
    item = dict(row); item["request_json"] = json.loads(item["request_json"]); item["progress_json"] = json.loads(item["progress_json"]); item["pending_payload_json"] = json.loads(item["pending_payload_json"]) if item["pending_payload_json"] else None; return item


def list_sessions(limit=20):
    with connect() as db: rows = db.execute("SELECT * FROM research_sessions ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def save_report(report_id, research_id, report, markdown):
    with connect() as db: db.execute("INSERT OR REPLACE INTO reports VALUES (?,?,?,?,?)", (report_id, research_id, json.dumps(report), markdown, datetime.now(timezone.utc).isoformat()))


def get_report(report_id):
    with connect() as db: row = db.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    if not row: return None
    item = dict(row); item["report_json"] = json.loads(item["report_json"]); return item
