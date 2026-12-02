"""SQLite RecordStore (T009, T039). Schema follows specs/.../data-model.md."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sqlite3
import uuid
from pathlib import Path

from .config import RETENTION_DAYS

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    unit_id TEXT PRIMARY KEY, source_key TEXT NOT NULL, ref TEXT, title TEXT NOT NULL,
    issuer TEXT, jurisdiction TEXT, authority_level TEXT NOT NULL, doc_type TEXT NOT NULL,
    language TEXT NOT NULL CHECK (language IN ('en','fr')), approved_url TEXT NOT NULL,
    parallel_unit_id TEXT
);
CREATE TABLE IF NOT EXISTS versions (
    version_id TEXT PRIMARY KEY, unit_id TEXT NOT NULL REFERENCES sources(unit_id),
    version_no INTEGER NOT NULL, content_sha256 TEXT NOT NULL, title TEXT, edition TEXT,
    effective_from TEXT,
    legal_status TEXT NOT NULL CHECK (legal_status IN ('in_force','proposed','not_in_force','superseded')),
    approval_status TEXT NOT NULL CHECK (approval_status IN ('pending','approved','retired')),
    approved_by TEXT, approved_at TEXT, created_at TEXT NOT NULL,
    UNIQUE (unit_id, version_no)
);
CREATE TABLE IF NOT EXISTS passages (
    passage_id TEXT PRIMARY KEY, version_id TEXT NOT NULL REFERENCES versions(version_id),
    locator TEXT NOT NULL, ref TEXT, heading TEXT, text TEXT NOT NULL, page INTEGER,
    anchor_url TEXT NOT NULL, flags TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS refresh_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT, unit_id TEXT NOT NULL, ran_at TEXT NOT NULL,
    result TEXT NOT NULL CHECK (result IN ('unchanged','changed_pending','failed')),
    reason TEXT, CHECK (result <> 'failed' OR reason IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS answers (
    answer_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, language TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('grounded_answer','clarification','referral','no_answer')),
    query_sha256 TEXT NOT NULL, query_text TEXT, context TEXT NOT NULL, citations TEXT NOT NULL,
    trace TEXT NOT NULL, config TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT, answer_id TEXT NOT NULL REFERENCES answers(answer_id),
    kind TEXT NOT NULL CHECK (kind IN ('incorrect','outdated','unsupported')),
    note TEXT CHECK (note IS NULL OR length(note) <= 500), created_at TEXT NOT NULL
);
"""


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class RecordStore:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_schema(self, reset: bool = False) -> None:
        with self.connect() as conn:
            if reset:
                for table in ("feedback", "answers", "refresh_log", "passages", "versions", "sources"):
                    conn.execute(f"DROP TABLE IF EXISTS {table}")
            conn.executescript(SCHEMA)

    # ---- answers ----
    def save_answer(self, *, language: str, outcome: str, query: str, context: dict,
                    citations: list, trace: list, config: dict) -> str:
        answer_id = str(uuid.uuid4())
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO answers VALUES (?,?,?,?,?,?,?,?,?,?)",
                (answer_id, now_iso(), language, outcome, sha256(query.strip()), None,
                 json.dumps(context), json.dumps(citations, ensure_ascii=False),
                 json.dumps(trace, ensure_ascii=False), json.dumps(config)),
            )
        return answer_id

    def get_answer(self, answer_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM answers WHERE answer_id = ?", (answer_id,)).fetchone()
        return _answer_row(row) if row else None

    # ---- feedback ----
    def add_feedback(self, answer_id: str, kind: str, note: str | None, query_text: str | None) -> int:
        with self.connect() as conn:
            row = conn.execute("SELECT query_sha256 FROM answers WHERE answer_id = ?", (answer_id,)).fetchone()
            if row is None:
                raise KeyError(answer_id)
            # Raw query text is retained only for flagged answers, and only if it matches the original.
            if query_text and sha256(query_text.strip()) == row["query_sha256"]:
                conn.execute("UPDATE answers SET query_text = ? WHERE answer_id = ?", (query_text.strip(), answer_id))
            cur = conn.execute(
                "INSERT INTO feedback (answer_id, kind, note, created_at) VALUES (?,?,?,?)",
                (answer_id, kind, note, now_iso()),
            )
            return int(cur.lastrowid)

    def flagged_answers(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT a.answer_id, a.created_at, a.language, a.outcome, a.query_text,
                          COUNT(f.feedback_id) AS flags, GROUP_CONCAT(DISTINCT f.kind) AS kinds,
                          MAX(f.created_at) AS last_flag_at
                   FROM answers a JOIN feedback f ON f.answer_id = a.answer_id
                   GROUP BY a.answer_id ORDER BY last_flag_at DESC"""
            ).fetchall()
        return [dict(r) for r in rows]

    def feedback_for(self, answer_id: str) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute("SELECT kind, note, created_at FROM feedback WHERE answer_id = ? ORDER BY feedback_id",
                                (answer_id,)).fetchall()
        return [dict(r) for r in rows]

    # ---- retention ----
    def purge(self, days: int = RETENTION_DAYS, now: dt.datetime | None = None) -> int:
        cutoff = ((now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(days=days)).replace(microsecond=0).isoformat()
        with self.connect() as conn:
            ids = [r[0] for r in conn.execute("SELECT answer_id FROM answers WHERE created_at < ?", (cutoff,))]
            conn.executemany("DELETE FROM feedback WHERE answer_id = ?", [(i,) for i in ids])
            conn.executemany("DELETE FROM answers WHERE answer_id = ?", [(i,) for i in ids])
        return len(ids)


def _answer_row(row: sqlite3.Row) -> dict:
    d = dict(row)
    for key in ("context", "citations", "trace", "config"):
        d[key] = json.loads(d[key])
    return d
