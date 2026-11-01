"""Tests for sqlite persistence repository behavior."""

from datetime import datetime, timezone

import tui_state.persistence as persistence_module
from tui_state.persistence import WorkflowPersistenceRepository
from tui_state.persistence_schema import PersistenceSchema
from tui_workflows.workflow import STATE_INTERRUPTED, Workflow


def _record(now: datetime):
    schema = PersistenceSchema()
    workflow = Workflow(
        workflow_id="wf-1",
        workflow_type="product.create",
        command="/product create",
        status=STATE_INTERRUPTED,
    )
    return schema.from_workflow(workflow, now=now, retention_days=5)


def test_repository_save_list_discard_and_expiry(tmp_path):
    repo = WorkflowPersistenceRepository(tmp_path)
    now = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)
    record = _record(now)

    assert repo.save_interrupted(record) is True
    records = repo.list_resumable(now=now)
    assert [item.workflow_id for item in records] == ["wf-1"]

    expired_ids = repo.sweep_expired(now=datetime(2026, 1, 11, 12, 0, tzinfo=timezone.utc))
    assert expired_ids == ["wf-1"]
    assert repo.list_resumable(now=now) == []

    assert repo.save_interrupted(record) is True
    assert repo.discard("wf-1") is True
    assert repo.discard("wf-1") is False


def test_repository_enters_degraded_mode_on_store_failure(tmp_path, monkeypatch):
    original_connect = persistence_module.sqlite3.connect

    def failing_connect(*args, **kwargs):
        raise persistence_module.sqlite3.Error("boom")

    monkeypatch.setattr(persistence_module.sqlite3, "connect", failing_connect)
    repo = WorkflowPersistenceRepository(tmp_path)

    assert repo.degraded_mode is True
    assert "persistence disabled" in str(repo.degraded_reason)

    monkeypatch.setattr(persistence_module.sqlite3, "connect", original_connect)
