"""Tests for the durable host process registry."""
from datetime import datetime, timedelta, timezone

import pytest

from brave_workflows.workflow.brave_workflows_process_registry import SQLiteProcessRegistry


def test_reservation_is_durable_and_idempotent(tmp_path):
    database = tmp_path / "processes.sqlite3"
    first = SQLiteProcessRegistry(database)
    record, created = first.reserve_start("run-1", "run-1:0", max_lifetime_seconds=60)
    assert created is True
    assert record.status == "starting"
    assert record.process_id is None

    reopened = SQLiteProcessRegistry(database)
    duplicate, created_again = reopened.reserve_start(
        "run-1", "run-1:0", max_lifetime_seconds=600
    )
    assert created_again is False
    assert duplicate == record
    assert duplicate.expires_at == record.expires_at


def test_process_identity_and_result_survive_reopen(tmp_path):
    database = tmp_path / "processes.sqlite3"
    registry = SQLiteProcessRegistry(database)
    registry.reserve_start("run-1", "run-1:task", max_lifetime_seconds=60)
    running = registry.attach_process("run-1", "run-1:task", "host-process-7")
    assert running.status == "running"
    assert running.process_id == "host-process-7"

    result = {"stdout": "ok", "stderr": "", "code": 0}
    completed = SQLiteProcessRegistry(database).transition(
        "host-process-7", "completed", result=result
    )
    assert completed.result == result
    assert SQLiteProcessRegistry(database).get("host-process-7") == completed


def test_terminal_transition_is_idempotent_but_cannot_be_rewritten(tmp_path):
    registry = SQLiteProcessRegistry(tmp_path / "processes.sqlite3")
    registry.reserve_start("run-1", "key", max_lifetime_seconds=60)
    registry.attach_process("run-1", "key", "pid-1")
    failed = registry.transition("pid-1", "failed", error="worker exited")
    assert registry.transition("pid-1", "failed", error="worker exited") == failed
    with pytest.raises(ValueError, match="terminal state"):
        registry.transition("pid-1", "completed", result={"stdout": "", "stderr": "", "code": 0})


def test_orphan_lookup_returns_only_uncheckpointed_active_processes(tmp_path):
    registry = SQLiteProcessRegistry(tmp_path / "processes.sqlite3")
    registry.reserve_start("run-1", "active-key", max_lifetime_seconds=60)
    registry.attach_process("run-1", "active-key", "pid-1")
    registry.reserve_start("run-1", "orphan-key", max_lifetime_seconds=60)
    registry.attach_process("run-1", "orphan-key", "pid-2")

    orphans = registry.list_orphans("run-1", {"active-key"})
    assert [record.process_id for record in orphans] == ["pid-2"]


def test_expiry_marks_active_records_without_claiming_to_kill_process(tmp_path):
    registry = SQLiteProcessRegistry(tmp_path / "processes.sqlite3")
    record, _ = registry.reserve_start("run-1", "key", max_lifetime_seconds=1)
    future = datetime.now(timezone.utc) + timedelta(seconds=2)
    expired = registry.expire_due(now=future)
    assert len(expired) == 1
    assert expired[0].status == "expired"
    assert expired[0].idempotency_key == record.idempotency_key
    assert registry.get_by_key("run-1", "key").status == "expired"


def test_invalid_inputs_and_memory_database_are_rejected(tmp_path):
    with pytest.raises(ValueError, match="durable file path"):
        SQLiteProcessRegistry(":memory:")
    registry = SQLiteProcessRegistry(tmp_path / "processes.sqlite3")
    with pytest.raises(ValueError, match="max_lifetime_seconds"):
        registry.reserve_start("run", "key", max_lifetime_seconds=float("nan"))
    with pytest.raises(ValueError, match="completed status"):
        registry.transition("unknown-process", "completed", result={})


def test_expiry_can_only_be_shortened_and_is_persisted(tmp_path):
    database = tmp_path / "processes.sqlite3"
    registry = SQLiteProcessRegistry(database)
    registry.reserve_start("run", "key", max_lifetime_seconds=600)
    registry.attach_process("run", "key", "pid")
    earlier = (datetime.now(timezone.utc) + timedelta(seconds=60)).isoformat()

    shortened = registry.shorten_expiry("pid", earlier)
    reopened = SQLiteProcessRegistry(database)
    assert reopened.get("pid").expires_at == shortened.expires_at

    with pytest.raises(ValueError, match="only be shortened"):
        reopened.shorten_expiry("pid", (datetime.now(timezone.utc) + timedelta(seconds=900)).isoformat())
