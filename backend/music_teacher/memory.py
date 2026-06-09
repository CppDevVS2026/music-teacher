"""SQLite-backed session, curriculum, and message persistence."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DB_PATH = Path(__file__).resolve().parent.parent / "music_teacher.db"

# ---------------------------------------------------------------------------
# Schema bootstrap
# ---------------------------------------------------------------------------

_SCHEMA = """\
CREATE TABLE IF NOT EXISTS sessions (
    id          TEXT PRIMARY KEY,
    student_name TEXT NOT NULL,
    piece_title  TEXT NOT NULL,
    piece_analysis TEXT,          -- JSON blob
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS concept_progress (
    session_id  TEXT NOT NULL,
    concept_id  TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'pending',
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (session_id, concept_id),
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

CREATE TABLE IF NOT EXISTS messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL,
    role        TEXT NOT NULL,
    content     TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    return conn


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------


def create_session(
    student_name: str,
    piece_title: str,
    piece_analysis: dict[str, Any] | None = None,
) -> str:
    """Create a new teaching session and return its id."""
    conn = _connect()
    session_id = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO sessions (id, student_name, piece_title, piece_analysis, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (session_id, student_name, piece_title, json.dumps(piece_analysis), now),
    )
    # Seed concept_progress rows if analysis provided
    if piece_analysis:
        for concept in piece_analysis.get("concepts", []):
            conn.execute(
                "INSERT INTO concept_progress (session_id, concept_id, status, updated_at) "
                "VALUES (?, ?, 'pending', ?)",
                (session_id, concept["id"], now),
            )
    conn.commit()
    conn.close()
    return session_id


def get_session(session_id: str) -> dict[str, Any] | None:
    """Return session row as dict, or None."""
    conn = _connect()
    row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    data = dict(row)
    data["piece_analysis"] = json.loads(data["piece_analysis"] or "{}")
    return data


def get_or_create_session(
    student_name: str,
    piece_title: str,
    piece_analysis: dict[str, Any] | None = None,
) -> str:
    """Return an existing session id for the same student+piece, or create one."""
    conn = _connect()
    row = conn.execute(
        "SELECT id FROM sessions WHERE student_name = ? AND piece_title = ?",
        (student_name, piece_title),
    ).fetchone()
    conn.close()
    if row:
        return row["id"]
    return create_session(student_name, piece_title, piece_analysis)


# ---------------------------------------------------------------------------
# Message helpers
# ---------------------------------------------------------------------------


def save_message(session_id: str, role: str, content: str) -> None:
    conn = _connect()
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
        (session_id, role, content, now),
    )
    conn.commit()
    conn.close()


def get_history(session_id: str) -> list[dict[str, str]]:
    """Return conversation history as a list of {role, content} dicts."""
    conn = _connect()
    rows = conn.execute(
        "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id",
        (session_id,),
    ).fetchall()
    conn.close()
    return [{"role": r["role"], "content": r["content"]} for r in rows]


# ---------------------------------------------------------------------------
# Curriculum state
# ---------------------------------------------------------------------------


def update_concept_status(session_id: str, concept_id: str, status: str) -> None:
    conn = _connect()
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "UPDATE concept_progress SET status = ?, updated_at = ? "
        "WHERE session_id = ? AND concept_id = ?",
        (status, now, session_id, concept_id),
    )
    conn.commit()
    conn.close()


def get_curriculum_state(session_id: str) -> dict[str, str]:
    """Return {concept_id: status} for the given session."""
    conn = _connect()
    rows = conn.execute(
        "SELECT concept_id, status FROM concept_progress WHERE session_id = ?",
        (session_id,),
    ).fetchall()
    conn.close()
    return {r["concept_id"]: r["status"] for r in rows}
