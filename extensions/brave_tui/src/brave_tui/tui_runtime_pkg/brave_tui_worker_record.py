"""Snapshot record for one runtime worker."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class WorkerRecord:
    """Tracks the lifecycle of one runtime worker for status surfaces."""

    worker_id: str
    name: str
    source_extension: str
    status: str
    started_at: datetime
    finished_at: datetime | None = None
    last_event: str = "runtime.worker.started"
    error: str = ""

    def elapsed_seconds(self, now: datetime) -> float:
        """Return seconds between start and finish, or start and now while running."""
        end = self.finished_at or now
        return max((end - self.started_at).total_seconds(), 0.0)
