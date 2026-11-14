"""SQLite index of session metadata. It holds no secret values."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from brave.core.session.session_record import SessionRecord

_ACTIVE_KEY = "active_session_id"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SessionIndex:
    """Stores session metadata and the active session id in one SQLite file."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self._db_path)) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    cwd TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE TABLE IF NOT EXISTS session_meta (key TEXT PRIMARY KEY, value TEXT)")

    @property
    def db_path(self) -> Path:
        return self._db_path

    def insert(self, record: SessionRecord) -> None:
        with closing(sqlite3.connect(self._db_path)) as conn, conn:
            conn.execute(
                "INSERT INTO sessions(session_id, name, cwd, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (
                    record.session_id,
                    record.name,
                    record.cwd,
                    record.created_at,
                    record.updated_at,
                ),
            )

    def all(self) -> list[SessionRecord]:
        with closing(sqlite3.connect(self._db_path)) as conn:
            rows = conn.execute(
                "SELECT session_id, name, cwd, created_at, updated_at FROM sessions "
                "ORDER BY updated_at DESC, session_id"
            ).fetchall()
        return [SessionRecord(*row) for row in rows]

    def get(self, session_id: str) -> SessionRecord | None:
        with closing(sqlite3.connect(self._db_path)) as conn:
            row = conn.execute(
                "SELECT session_id, name, cwd, created_at, updated_at FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        return SessionRecord(*row) if row else None

    def rename(self, session_id: str, name: str) -> None:
        with closing(sqlite3.connect(self._db_path)) as conn, conn:
            conn.execute(
                "UPDATE sessions SET name = ?, updated_at = ? WHERE session_id = ?",
                (name, utc_now_iso(), session_id),
            )

    def touch(self, session_id: str, cwd: str | None = None) -> None:
        with closing(sqlite3.connect(self._db_path)) as conn, conn:
            if cwd is None:
                conn.execute(
                    "UPDATE sessions SET updated_at = ? WHERE session_id = ?",
                    (utc_now_iso(), session_id),
                )
            else:
                conn.execute(
                    "UPDATE sessions SET updated_at = ?, cwd = ? WHERE session_id = ?",
                    (utc_now_iso(), cwd, session_id),
                )

    def delete(self, session_id: str) -> bool:
        with closing(sqlite3.connect(self._db_path)) as conn, conn:
            cursor = conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        return cursor.rowcount > 0

    def active_id(self) -> str | None:
        with closing(sqlite3.connect(self._db_path)) as conn:
            row = conn.execute("SELECT value FROM session_meta WHERE key = ?", (_ACTIVE_KEY,)).fetchone()
        return str(row[0]) if row and row[0] else None

    def set_active_id(self, session_id: str | None) -> None:
        with closing(sqlite3.connect(self._db_path)) as conn, conn:
            if session_id is None:
                conn.execute("DELETE FROM session_meta WHERE key = ?", (_ACTIVE_KEY,))
            else:
                conn.execute(
                    "INSERT INTO session_meta(key, value) VALUES (?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (_ACTIVE_KEY, session_id),
                )
