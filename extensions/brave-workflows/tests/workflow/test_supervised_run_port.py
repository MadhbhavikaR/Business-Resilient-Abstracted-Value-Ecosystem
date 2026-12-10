"""Tests for DurableRunPort with a host-backend fake."""
from datetime import datetime, timedelta, timezone

import pytest

from brave_workflows.workflow.brave_workflows_process_registry import SQLiteProcessRegistry
from brave_workflows.workflow.brave_workflows_run_port import ProcessResult, ProcessStatus
from brave_workflows.workflow.brave_workflows_supervised_run_port import DurableRunPort


class FakeBackend:
    def __init__(self):
        self.processes = {}
        self.starts = 0
        self.terminated = []
        self.expiries = {}

    def start(self, configuration, *, run_id, idempotency_key, expires_at):
        self.starts += 1
        process_id = f"host-{self.starts}"
        self.processes[(run_id, idempotency_key)] = process_id
        self.expiries[process_id] = expires_at
        return process_id

    def find_by_key(self, run_id, idempotency_key):
        return self.processes.get((run_id, idempotency_key))

    def status(self, process_id):
        return ProcessStatus("running")

    def terminate(self, process_id, reason):
        self.terminated.append((process_id, reason))

    def set_expiry(self, process_id, expires_at):
        self.expiries[process_id] = expires_at

    def execute(self, configuration):
        return ProcessResult("sync", "", 0)

    def execute_idempotent(self, configuration, idempotency_key):
        return ProcessResult(idempotency_key, "", 0)


def test_start_is_idempotent_across_adapter_restart(tmp_path):
    database = tmp_path / "registry.sqlite3"
    backend = FakeBackend()
    first = DurableRunPort(SQLiteProcessRegistry(database), backend, max_process_lifetime_seconds=300)
    config = {"run": {"script": "host-approved"}}
    handle = first.start(config, "run-a:task-1")
    second = DurableRunPort(SQLiteProcessRegistry(database), backend, max_process_lifetime_seconds=300)
    repeated = second.start(config, "run-a:task-1")
    assert repeated == handle
    assert backend.starts == 1


def test_ambiguous_start_refuses_duplicate_when_backend_cannot_reconcile(tmp_path):
    class LostBackend(FakeBackend):
        def find_by_key(self, run_id, idempotency_key):
            return None

    registry = SQLiteProcessRegistry(tmp_path / "registry.sqlite3")
    registry.reserve_start("run-a", "run-a:task-1", max_lifetime_seconds=300)
    port = DurableRunPort(registry, LostBackend(), max_process_lifetime_seconds=300)
    with pytest.raises(RuntimeError, match="refusing duplicate launch"):
        port.start({}, "run-a:task-1")


def test_status_persists_completed_result(tmp_path):
    class CompletedBackend(FakeBackend):
        def status(self, process_id):
            return ProcessStatus("completed", ProcessResult("ok", "", 0))

    backend = CompletedBackend()
    port = DurableRunPort(
        SQLiteProcessRegistry(tmp_path / "registry.sqlite3"),
        backend,
        max_process_lifetime_seconds=300,
    )
    handle = port.start({}, "run-a:task-1")
    assert port.get_status(handle.process_id).status == "completed"
    assert port.get_result(handle.process_id) == ProcessResult("ok", "", 0)


def test_expiry_is_shortened_in_registry_and_backend(tmp_path):
    backend = FakeBackend()
    port = DurableRunPort(
        SQLiteProcessRegistry(tmp_path / "registry.sqlite3"),
        backend,
        max_process_lifetime_seconds=300,
    )
    handle = port.start({}, "run-a:task-1")
    earlier = (datetime.now(timezone.utc) + timedelta(seconds=60)).isoformat()
    port.set_expiry(handle.process_id, earlier)
    assert backend.expiries[handle.process_id] == earlier
    with pytest.raises(ValueError, match="only be shortened"):
        port.set_expiry(
            handle.process_id,
            (datetime.now(timezone.utc) + timedelta(seconds=600)).isoformat(),
        )


def test_orphan_cleanup_and_run_cancellation_terminate_owned_processes(tmp_path):
    backend = FakeBackend()
    port = DurableRunPort(
        SQLiteProcessRegistry(tmp_path / "registry.sqlite3"),
        backend,
        max_process_lifetime_seconds=300,
    )
    orphan = port.start({}, "run-a:orphan")
    active = port.start({}, "run-a:active")
    port.cleanup_orphans("run-a", {"run-a:active"})
    assert backend.terminated == [
        (orphan.process_id, "workflow checkpoint no longer owns process")
    ]
    port.cancel_run("run-a", "caller cancelled")
    assert backend.terminated[-1] == (active.process_id, "caller cancelled")
    assert port.get_status(active.process_id).status == "failed"


def test_awaited_calls_use_host_idempotency_contract(tmp_path):
    backend = FakeBackend()
    port = DurableRunPort(
        SQLiteProcessRegistry(tmp_path / "registry.sqlite3"),
        backend,
        max_process_lifetime_seconds=300,
    )
    assert port.execute_idempotent({}, "run-a:awaited") == ProcessResult("run-a:awaited", "", 0)
