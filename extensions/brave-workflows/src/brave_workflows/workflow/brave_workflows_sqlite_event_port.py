"""SQLite-backed durable event port for single-host workflow deployments.

The adapter uses WAL mode and transactional per-subscription queues. It provides
at-least-once delivery across process restarts, idempotent publish/ack, delayed
redelivery for rejected messages, and a bounded dead-letter policy.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from brave_workflows.workflow.brave_workflows_event_port import (
    EventDelivery,
    WorkflowEventPort,
    WorkflowEventSubscription,
)


class SQLiteWorkflowEventPort(WorkflowEventPort):
    """Durable, per-subscription event queues backed by one SQLite database.

    This adapter is intended for single-host deployments where the database
    file is on reliable local storage. Each subscription is durable and gets
    messages published while it exists. Acknowledgements are idempotent.
    Rejected messages become visible after retry_delay_seconds; after
    max_delivery_attempts they are moved to the dead-letter table.
    """

    def __init__(
        self,
        database_path: str | Path,
        *,
        retry_delay_seconds: float = 0.25,
        visibility_timeout_seconds: float = 30.0,
        max_delivery_attempts: int = 5,
        poll_interval_seconds: float = 0.05,
    ) -> None:
        if retry_delay_seconds < 0 or visibility_timeout_seconds <= 0 or poll_interval_seconds <= 0:
            raise ValueError(
                "retry delay must be non-negative; visibility timeout and poll interval must be positive"
            )
        if max_delivery_attempts < 1:
            raise ValueError("max delivery attempts must be at least one")
        self._path = str(database_path)
        self._retry_delay = float(retry_delay_seconds)
        self._visibility_timeout = float(visibility_timeout_seconds)
        self._max_attempts = int(max_delivery_attempts)
        self._poll_interval = float(poll_interval_seconds)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path, timeout=30, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 30000")
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS workflow_subscriptions (
                    subscription_id TEXT PRIMARY KEY,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workflow_deliveries (
                    subscription_id TEXT NOT NULL,
                    delivery_id TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    available_at REAL NOT NULL,
                    acknowledged_at REAL,
                    lease_token TEXT,
                    PRIMARY KEY (subscription_id, delivery_id),
                    FOREIGN KEY (subscription_id)
                        REFERENCES workflow_subscriptions(subscription_id)
                );
                CREATE INDEX IF NOT EXISTS workflow_deliveries_ready
                    ON workflow_deliveries(subscription_id, acknowledged_at, available_at);
                CREATE TABLE IF NOT EXISTS workflow_dead_letters (
                    subscription_id TEXT NOT NULL,
                    delivery_id TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    attempts INTEGER NOT NULL,
                    dead_lettered_at REAL NOT NULL,
                    PRIMARY KEY (subscription_id, delivery_id)
                );
                """
            )
            columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(workflow_deliveries)")
            }
            if "lease_token" not in columns:
                connection.execute("ALTER TABLE workflow_deliveries ADD COLUMN lease_token TEXT")

    @staticmethod
    def _encode_event(event: dict[str, Any]) -> tuple[str, str]:
        if not isinstance(event, dict):
            raise TypeError("published event must be an object")
        event_id = event.get("id")
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("published CloudEvent must contain a non-empty string id")
        try:
            encoded = json.dumps(
                event, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("published event must be finite JSON data") from exc
        return event_id, encoded

    def publish(self, event: dict[str, Any]) -> None:
        """Fan out an event to every durable subscription, idempotently."""
        delivery_id, encoded = self._encode_event(event)
        now = time.time()
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            subscriptions = connection.execute(
                "SELECT subscription_id FROM workflow_subscriptions"
            ).fetchall()
            for row in subscriptions:
                subscription_id = row["subscription_id"]
                connection.execute(
                    """
                    INSERT OR IGNORE INTO workflow_deliveries
                        (subscription_id, delivery_id, event_json, attempts, available_at)
                    VALUES (?, ?, ?, 0, ?)
                    """,
                    (subscription_id, delivery_id, encoded, now),
                )
                stored = connection.execute(
                    """
                    SELECT event_json FROM workflow_deliveries
                    WHERE subscription_id = ? AND delivery_id = ?
                    UNION ALL
                    SELECT event_json FROM workflow_dead_letters
                    WHERE subscription_id = ? AND delivery_id = ?
                    LIMIT 1
                    """,
                    (subscription_id, delivery_id, subscription_id, delivery_id),
                ).fetchone()
                if stored is not None and stored["event_json"] != encoded:
                    raise ValueError(
                        f"CloudEvent id {delivery_id!r} was reused with a different payload"
                    )
            connection.commit()

    def subscribe(self, subscription_id: str) -> WorkflowEventSubscription:
        """Create or resume a durable queue with a stable subscription ID."""
        if not isinstance(subscription_id, str) or not subscription_id.strip():
            raise ValueError("subscription ID must be a non-empty string")
        with closing(self._connect()) as connection:
            connection.execute(
                "INSERT OR IGNORE INTO workflow_subscriptions(subscription_id, created_at) VALUES (?, ?)",
                (subscription_id, time.time()),
            )
        return _SQLiteSubscription(self, subscription_id)

    def dead_letters(self, subscription_id: str) -> list[dict[str, Any]]:
        """Return dead-letter records for operational inspection."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT delivery_id, event_json, attempts, dead_lettered_at
                FROM workflow_dead_letters WHERE subscription_id = ?
                ORDER BY dead_lettered_at, delivery_id
                """,
                (subscription_id,),
            ).fetchall()
        return [
            {
                "delivery_id": row["delivery_id"],
                "event": json.loads(row["event_json"]),
                "attempts": row["attempts"],
                "dead_lettered_at": row["dead_lettered_at"],
            }
            for row in rows
        ]


class _SQLiteSubscription(WorkflowEventSubscription):
    def __init__(self, port: SQLiteWorkflowEventPort, subscription_id: str) -> None:
        self._port = port
        self._subscription_id = subscription_id
        self._closed = False
        self._lock = threading.Lock()

    def receive(self, timeout_seconds: float | None = None) -> EventDelivery | None:
        """Claim the oldest ready message; an unacked claim is visible after restart."""
        if self._closed:
            return None
        timeout = None if timeout_seconds is None else max(0.0, float(timeout_seconds))
        deadline = None if timeout is None else time.monotonic() + timeout
        while not self._closed:
            with self._lock, closing(self._port._connect()) as connection:
                now = time.time()
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    """
                    SELECT delivery_id, event_json, attempts
                    FROM workflow_deliveries
                    WHERE subscription_id = ?
                      AND acknowledged_at IS NULL
                      AND available_at <= ?
                    ORDER BY rowid
                    LIMIT 1
                    """,
                    (self._subscription_id, now),
                ).fetchone()
                if row is not None:
                    attempts = int(row["attempts"]) + 1
                    delivery_id = str(row["delivery_id"])
                    lease_token = uuid.uuid4().hex
                    connection.execute(
                        """
                        UPDATE workflow_deliveries
                        SET attempts = ?, available_at = ?, lease_token = ?
                        WHERE subscription_id = ? AND delivery_id = ?
                        """,
                        (
                            attempts,
                            now + self._port._visibility_timeout,
                            lease_token,
                            self._subscription_id,
                            delivery_id,
                        ),
                    )
                    connection.commit()
                    event = json.loads(row["event_json"])
                    return EventDelivery(
                        event=event,
                        delivery_id=delivery_id,
                        _acknowledge=lambda delivery_id=delivery_id, lease_token=lease_token: self._ack(delivery_id, lease_token),
                        _reject=lambda delivery_id=delivery_id, lease_token=lease_token: self._reject(delivery_id, lease_token),
                    )
                connection.commit()
            if deadline is not None and time.monotonic() >= deadline:
                return None
            sleep_for = self._port._poll_interval
            if deadline is not None:
                sleep_for = min(sleep_for, max(0.0, deadline - time.monotonic()))
            time.sleep(sleep_for)
        return None

    def _ack(self, delivery_id: str, lease_token: str) -> None:
        with self._lock, closing(self._port._connect()) as connection:
            connection.execute(
                """
                UPDATE workflow_deliveries
                SET acknowledged_at = ?, lease_token = NULL
                WHERE subscription_id = ? AND delivery_id = ?
                  AND acknowledged_at IS NULL AND lease_token = ?
                """,
                (time.time(), self._subscription_id, delivery_id, lease_token),
            )

    def _reject(self, delivery_id: str, lease_token: str) -> None:
        with self._lock, closing(self._port._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """
                SELECT event_json, attempts FROM workflow_deliveries
                WHERE subscription_id = ? AND delivery_id = ?
                  AND acknowledged_at IS NULL AND lease_token = ?
                """,
                (self._subscription_id, delivery_id, lease_token),
            ).fetchone()
            if row is None:
                connection.commit()
                return
            attempts = int(row["attempts"])
            if attempts >= self._port._max_attempts:
                connection.execute(
                    """
                    INSERT OR IGNORE INTO workflow_dead_letters
                        (subscription_id, delivery_id, event_json, attempts, dead_lettered_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        self._subscription_id,
                        delivery_id,
                        row["event_json"],
                        attempts,
                        time.time(),
                    ),
                )
                connection.execute(
                    "DELETE FROM workflow_deliveries WHERE subscription_id = ? AND delivery_id = ?",
                    (self._subscription_id, delivery_id),
                )
            else:
                connection.execute(
                    """
                    UPDATE workflow_deliveries
                    SET available_at = ?, lease_token = NULL
                    WHERE subscription_id = ? AND delivery_id = ? AND lease_token = ?
                    """,
                    (
                        time.time() + self._port._retry_delay,
                        self._subscription_id,
                        delivery_id,
                        lease_token,
                    ),
                )
            connection.commit()

    def close(self) -> None:
        """Release this process-local subscription handle; durable queue state remains."""
        self._closed = True
