"""SQLite-backed persistence repository for resumable workflows."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from tui_state.persisted_workflow import PersistedWorkflow
from tui_state.persistence_schema import PersistenceSchema


class WorkflowPersistenceRepository:
    """Persists interrupted workflows and retrieves resumable snapshots."""

    def __init__(self, home_root: Path, schema: PersistenceSchema | None = None) -> None:
        self._home_root = Path(home_root).expanduser()
        self._schema = schema or PersistenceSchema()
        self._db_path = self._home_root / "state" / "workflows.db"
        self._degraded_reason: str | None = None
        self._ensure_store()

    @property
    def db_path(self) -> Path:
        return self._db_path

    @property
    def degraded_mode(self) -> bool:
        return self._degraded_reason is not None

    @property
    def degraded_reason(self) -> str | None:
        return self._degraded_reason

    def _ensure_store(self) -> None:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with sqlite3.connect(self._db_path) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS workflows (
                        workflow_id TEXT PRIMARY KEY,
                        workflow_type TEXT NOT NULL,
                        command TEXT NOT NULL,
                        status TEXT NOT NULL,
                        current_step TEXT,
                        context TEXT NOT NULL,
                        participating_extensions TEXT NOT NULL,
                        artifact_refs TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        expires_at TEXT NOT NULL,
                        schema_version INTEGER NOT NULL
                    )
                    """
                )
                conn.commit()
        except sqlite3.Error as exc:
            self._degraded_reason = f"persistence disabled: {exc}"

    def save_interrupted(self, record: PersistedWorkflow) -> bool:
        if self.degraded_mode:
            return False
        encoded = self._schema.encode(record)
        try:
            with sqlite3.connect(self._db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO workflows(
                        workflow_id, workflow_type, command, status, current_step,
                        context, participating_extensions, artifact_refs,
                        created_at, updated_at, expires_at, schema_version
                    ) VALUES (
                        :workflow_id, :workflow_type, :command, :status, :current_step,
                        :context, :participating_extensions, :artifact_refs,
                        :created_at, :updated_at, :expires_at, :schema_version
                    )
                    ON CONFLICT(workflow_id) DO UPDATE SET
                        workflow_type=excluded.workflow_type,
                        command=excluded.command,
                        status=excluded.status,
                        current_step=excluded.current_step,
                        context=excluded.context,
                        participating_extensions=excluded.participating_extensions,
                        artifact_refs=excluded.artifact_refs,
                        created_at=excluded.created_at,
                        updated_at=excluded.updated_at,
                        expires_at=excluded.expires_at,
                        schema_version=excluded.schema_version
                    """,
                    encoded,
                )
                conn.commit()
            return True
        except sqlite3.Error as exc:
            self._degraded_reason = f"persistence degraded after write failure: {exc}"
            return False

    def list_resumable(self, now: datetime | None = None) -> list[PersistedWorkflow]:
        if self.degraded_mode:
            return []
        current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        current_iso = current.isoformat().replace("+00:00", "Z")
        try:
            with sqlite3.connect(self._db_path) as conn:
                conn.row_factory = sqlite3.Row
                rows = conn.execute(
                    """
                    SELECT * FROM workflows
                    WHERE expires_at > ?
                    ORDER BY updated_at DESC
                    """,
                    (current_iso,),
                ).fetchall()
        except sqlite3.Error as exc:
            self._degraded_reason = f"persistence degraded after read failure: {exc}"
            return []

        return [self._schema.decode(dict(row)) for row in rows]

    def discard(self, workflow_id: str) -> bool:
        if self.degraded_mode:
            return False
        try:
            with sqlite3.connect(self._db_path) as conn:
                cursor = conn.execute("DELETE FROM workflows WHERE workflow_id = ?", (workflow_id,))
                conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as exc:
            self._degraded_reason = f"persistence degraded after discard failure: {exc}"
            return False

    def sweep_expired(self, now: datetime | None = None) -> list[str]:
        if self.degraded_mode:
            return []
        current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        current_iso = current.isoformat().replace("+00:00", "Z")
        try:
            with sqlite3.connect(self._db_path) as conn:
                conn.row_factory = sqlite3.Row
                expired = conn.execute(
                    "SELECT workflow_id FROM workflows WHERE expires_at <= ?",
                    (current_iso,),
                ).fetchall()
                conn.execute("DELETE FROM workflows WHERE expires_at <= ?", (current_iso,))
                conn.commit()
        except sqlite3.Error as exc:
            self._degraded_reason = f"persistence degraded after sweep failure: {exc}"
            return []
        return [str(row["workflow_id"]) for row in expired]
