"""Durable SQLite registry primitives for host-managed workflow processes.

The registry is separate from OS process creation. A host supervisor must
reserve before spawning, persist the stable OS identity before returning a
handle, and reconcile ambiguous starting records after a crash.
"""
from __future__ import annotations

from contextlib import closing
import json
import math
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_TERMINAL = {"completed", "failed", "expired", "missing", "cancelled"}
_ACTIVE = {"starting", "running"}


@dataclass(frozen=True)
class RegisteredProcess:
    """Persisted process ownership and lifecycle snapshot."""
    run_id: str
    idempotency_key: str
    process_id: str | None
    status: str
    created_at: str
    updated_at: str
    expires_at: str
    result: dict[str, Any] | None = None
    error: str | None = None


class SQLiteProcessRegistry:
    """Transactional, restart-safe process registry for a single host.

    Use durable local storage. SQLite WAL supports multiple local processes,
    but this class is not intended for a shared network filesystem.
    """

    def __init__(self, database_path: str | Path, *, busy_timeout_seconds: float = 10.0) -> None:
        if (
            isinstance(busy_timeout_seconds, bool)
            or not isinstance(busy_timeout_seconds, (int, float))
            or not math.isfinite(busy_timeout_seconds)
            or busy_timeout_seconds <= 0
        ):
            raise ValueError("busy_timeout_seconds must be finite and positive")
        if str(database_path) == ":memory:":
            raise ValueError("SQLiteProcessRegistry requires a durable file path")
        self._path = Path(database_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._timeout = float(busy_timeout_seconds)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path, timeout=self._timeout, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute(f"PRAGMA busy_timeout = {int(self._timeout * 1000)}")
        connection.execute("PRAGMA synchronous = FULL")
        return connection

    def _initialize(self) -> None:
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_processes (
                    run_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    process_id TEXT UNIQUE,
                    status TEXT NOT NULL CHECK (
                        status IN ('starting', 'running', 'completed', 'failed',
                                   'expired', 'missing', 'cancelled')
                    ),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    result_json TEXT,
                    error TEXT,
                    PRIMARY KEY (run_id, idempotency_key)
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS workflow_processes_run_status "
                "ON workflow_processes(run_id, status)"
            )

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _iso(value: datetime) -> str:
        return value.astimezone(timezone.utc).isoformat()

    @staticmethod
    def _record(row: sqlite3.Row | None) -> RegisteredProcess | None:
        if row is None:
            return None
        result = json.loads(row["result_json"]) if row["result_json"] is not None else None
        return RegisteredProcess(
            run_id=row["run_id"],
            idempotency_key=row["idempotency_key"],
            process_id=row["process_id"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            expires_at=row["expires_at"],
            result=result,
            error=row["error"],
        )

    def reserve_start(
        self, run_id: str, idempotency_key: str, *, max_lifetime_seconds: float
    ) -> tuple[RegisteredProcess, bool]:
        """Atomically reserve a launch key and return (record, newly_reserved).

        A prior reservation is never replaced or relaunched. A prior starting
        row is ambiguous after a crash; reconcile it with the host supervisor
        rather than blindly starting a second process.
        """
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("run_id must be a non-empty string")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key must be a non-empty string")
        if (
            isinstance(max_lifetime_seconds, bool)
            or not isinstance(max_lifetime_seconds, (int, float))
            or not math.isfinite(max_lifetime_seconds)
            or max_lifetime_seconds <= 0
        ):
            raise ValueError("max_lifetime_seconds must be finite and positive")
        now = self._now()
        timestamp = self._iso(now)
        expiry = self._iso(now + timedelta(seconds=float(max_lifetime_seconds)))
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                INSERT INTO workflow_processes
                    (run_id, idempotency_key, status, created_at, updated_at, expires_at)
                VALUES (?, ?, 'starting', ?, ?, ?)
                ON CONFLICT(run_id, idempotency_key) DO NOTHING
                """,
                (run_id, idempotency_key, timestamp, timestamp, expiry),
            )
            created = connection.execute("SELECT changes()").fetchone()[0] == 1
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE run_id = ? AND idempotency_key = ?",
                (run_id, idempotency_key),
            ).fetchone()
            connection.commit()
        record = self._record(row)
        if record is None:
            raise RuntimeError("process reservation disappeared during transaction")
        return record, created

    def attach_process(self, run_id: str, idempotency_key: str, process_id: str) -> RegisteredProcess:
        """Persist stable host identity and move starting to running."""
        if not isinstance(process_id, str) or not process_id.strip():
            raise ValueError("process_id must be a non-empty string")
        now = self._iso(self._now())
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE run_id = ? AND idempotency_key = ?",
                (run_id, idempotency_key),
            ).fetchone()
            record = self._record(row)
            if record is None:
                connection.rollback()
                raise KeyError("process reservation does not exist")
            if record.process_id == process_id and record.status == "running":
                connection.commit()
                return record
            if record.status != "starting" or record.process_id is not None:
                connection.rollback()
                raise ValueError(f"cannot attach a process to registry state {record.status!r}")
            connection.execute(
                """
                UPDATE workflow_processes
                SET process_id = ?, status = 'running', updated_at = ?
                WHERE run_id = ? AND idempotency_key = ?
                """,
                (process_id, now, run_id, idempotency_key),
            )
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE run_id = ? AND idempotency_key = ?",
                (run_id, idempotency_key),
            ).fetchone()
            connection.commit()
        attached = self._record(row)
        if attached is None:
            raise RuntimeError("attached process disappeared")
        return attached

    def transition(
        self,
        process_id: str,
        status: str,
        *,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> RegisteredProcess:
        """Persist a terminal outcome; repeated identical writes are safe."""
        if status not in _TERMINAL:
            raise ValueError(f"unsupported terminal process status: {status!r}")
        if status == "completed":
            if (
                not isinstance(result, dict)
                or not isinstance(result.get("stdout"), str)
                or not isinstance(result.get("stderr"), str)
                or isinstance(result.get("code"), bool)
                or not isinstance(result.get("code"), int)
                or error is not None
            ):
                raise ValueError("completed status requires stdout, stderr, integer code, and no error")
        elif result is not None or (error is not None and not isinstance(error, str)):
            raise ValueError("non-completed status cannot contain a result and error must be text")
        result_json = (
            json.dumps(result, separators=(",", ":"), sort_keys=True)
            if result is not None
            else None
        )
        now = self._iso(self._now())
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE process_id = ?", (process_id,)
            ).fetchone()
            record = self._record(row)
            if record is None:
                connection.rollback()
                raise KeyError("process id is not registered")
            if record.status in _TERMINAL:
                if record.status == status and record.result == result and record.error == error:
                    connection.commit()
                    return record
                connection.rollback()
                raise ValueError(f"process already reached terminal state {record.status!r}")
            connection.execute(
                """
                UPDATE workflow_processes
                SET status = ?, updated_at = ?, result_json = ?, error = ?
                WHERE process_id = ?
                """,
                (status, now, result_json, error, process_id),
            )
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE process_id = ?", (process_id,)
            ).fetchone()
            connection.commit()
        updated = self._record(row)
        if updated is None:
            raise RuntimeError("updated process disappeared")
        return updated

    def shorten_expiry(self, process_id: str, expires_at: str) -> RegisteredProcess:
        """Persist an earlier absolute expiry; extending a reservation is forbidden."""
        try:
            requested = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        except (AttributeError, ValueError) as error:
            raise ValueError("expires_at must be an ISO-8601 timestamp") from error
        if requested.tzinfo is None:
            raise ValueError("expires_at must include a timezone")
        normalized = self._iso(requested)
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE process_id = ?", (process_id,)
            ).fetchone()
            record = self._record(row)
            if record is None:
                connection.rollback()
                raise KeyError("process id is not registered")
            if record.status not in _ACTIVE:
                connection.rollback()
                raise ValueError(f"cannot change expiry for process in state {record.status!r}")
            if normalized > record.expires_at:
                connection.rollback()
                raise ValueError("process expiry may only be shortened")
            connection.execute(
                "UPDATE workflow_processes SET expires_at = ?, updated_at = ? WHERE process_id = ?",
                (normalized, self._iso(self._now()), process_id),
            )
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE process_id = ?", (process_id,)
            ).fetchone()
            connection.commit()
        updated = self._record(row)
        if updated is None:
            raise RuntimeError("updated process disappeared")
        return updated

    def get(self, process_id: str) -> RegisteredProcess | None:
        """Look up a process by its stable host identifier."""
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE process_id = ?", (process_id,)
            ).fetchone()
        return self._record(row)

    def get_by_key(self, run_id: str, idempotency_key: str) -> RegisteredProcess | None:
        """Look up the durable reservation for a run/task key."""
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT * FROM workflow_processes WHERE run_id = ? AND idempotency_key = ?",
                (run_id, idempotency_key),
            ).fetchone()
        return self._record(row)

    def list_run(self, run_id: str) -> list[RegisteredProcess]:
        """Return every registered process for a workflow run."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM workflow_processes WHERE run_id = ? ORDER BY created_at, idempotency_key",
                (run_id,),
            ).fetchall()
        return [record for row in rows if (record := self._record(row)) is not None]

    def list_orphans(self, run_id: str, active_idempotency_keys: set[str]) -> list[RegisteredProcess]:
        """Return active host processes absent from the workflow checkpoint."""
        if not isinstance(active_idempotency_keys, set) or any(
            not isinstance(key, str) or not key for key in active_idempotency_keys
        ):
            raise ValueError("active_idempotency_keys must be a set of non-empty strings")
        return [
            record for record in self.list_run(run_id)
            if record.status in _ACTIVE and record.idempotency_key not in active_idempotency_keys
        ]

    def expire_due(self, *, now: datetime | None = None) -> list[RegisteredProcess]:
        """Mark active records past maximum lifetime as expired.

        This is a registry transition only; the host supervisor must also
        terminate the corresponding OS process tree.
        """
        current = now or self._now()
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        timestamp = self._iso(current)
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                UPDATE workflow_processes
                SET status = 'expired', updated_at = ?
                WHERE status IN ('starting', 'running') AND expires_at <= ?
                """,
                (timestamp, timestamp),
            )
            rows = connection.execute(
                "SELECT * FROM workflow_processes WHERE status = 'expired' AND updated_at = ?",
                (timestamp,),
            ).fetchall()
            connection.commit()
        return [record for row in rows if (record := self._record(row)) is not None]
