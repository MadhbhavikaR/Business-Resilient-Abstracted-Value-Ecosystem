"""Tests for resumable workflow reminder schedule behavior."""

from datetime import datetime, timezone

from tui_state.persisted_workflow import PersistedWorkflow
from tui_runtime_pkg.reminders import ReminderScheduler


def _record(workflow_id: str, expires_at: str) -> PersistedWorkflow:
    return PersistedWorkflow(
        workflow_id=workflow_id,
        workflow_type="x",
        command="/x",
        status="INTERRUPTED",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
        expires_at=expires_at,
        schema_version=1,
    )


def test_reminder_emits_every_interval_and_not_before():
    scheduler = ReminderScheduler(interval_days=5, near_expiry_days=2)
    now = datetime(2026, 1, 5, tzinfo=timezone.utc)
    records = [_record("wf-1", "2026-02-01T00:00:00Z")]

    first = scheduler.evaluate(records, now=now)
    second = scheduler.evaluate(records, now=datetime(2026, 1, 8, tzinfo=timezone.utc))
    third = scheduler.evaluate(records, now=datetime(2026, 1, 11, tzinfo=timezone.utc))

    assert first is not None
    assert second is None
    assert third is not None


def test_reminder_marks_near_expiry_as_high_severity():
    scheduler = ReminderScheduler(interval_days=5, near_expiry_days=2)
    records = [_record("wf-7", "2026-01-06T00:00:00Z")]

    reminder = scheduler.evaluate(records, now=datetime(2026, 1, 5, tzinfo=timezone.utc))

    assert reminder is not None
    assert reminder["severity"] == "high"
    assert reminder["near_expiry_workflow_id"] == "wf-7"
