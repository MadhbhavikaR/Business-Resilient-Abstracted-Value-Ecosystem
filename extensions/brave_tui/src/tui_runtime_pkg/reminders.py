"""Reminder scheduling for resumable interrupted workflows."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from tui_state.persisted_workflow import PersistedWorkflow


class ReminderScheduler:
    """Computes reminder notifications without mutating workflow expiry."""

    def __init__(self, interval_days: int = 5, near_expiry_days: int = 2) -> None:
        self._interval = timedelta(days=max(1, int(interval_days)))
        self._near_expiry = timedelta(days=max(1, int(near_expiry_days)))
        self._last_emitted_at: datetime | None = None

    def evaluate(
        self,
        records: list[PersistedWorkflow],
        now: datetime | None = None,
    ) -> dict[str, object] | None:
        if not records:
            return None
        current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        if self._last_emitted_at and current - self._last_emitted_at < self._interval:
            return None

        near_expiry = self._find_near_expiry(records, current)
        self._last_emitted_at = current
        return {
            "event": "resume.reminder",
            "count": len(records),
            "severity": "high" if near_expiry else "normal",
            "near_expiry_workflow_id": near_expiry,
        }

    def _find_near_expiry(
        self,
        records: list[PersistedWorkflow],
        now: datetime,
    ) -> str | None:
        for record in records:
            expires_at = datetime.fromisoformat(record.expires_at.replace("Z", "+00:00"))
            if expires_at - now <= self._near_expiry:
                return record.workflow_id
        return None
