"""Durable RunPort adapter around a host-owned process backend.

The backend is the security boundary: it must launch only host-approved
configurations, persist a recoverable process identity before returning,
capture bounded output, and terminate the complete process tree.
"""
from __future__ import annotations

from typing import Protocol

from brave_workflows.workflow.brave_workflows_process_registry import SQLiteProcessRegistry
from brave_workflows.workflow.brave_workflows_run_port import (
    ProcessHandle,
    ProcessResult,
    ProcessStatus,
    RunPort,
)


class HostProcessBackend(Protocol):
    """Operations supplied by the actual host process/container runtime."""

    def start(self, configuration: dict, *, run_id: str, idempotency_key: str, expires_at: str) -> str:
        """Launch an approved configuration and return a stable process ID."""

    def find_by_key(self, run_id: str, idempotency_key: str) -> str | None:
        """Recover a process launched before a crash but not yet registered."""

    def status(self, process_id: str) -> ProcessStatus:
        """Inspect a process, including after the adapter itself restarted."""

    def terminate(self, process_id: str, reason: str) -> None:
        """Idempotently terminate the complete process tree."""

    def set_expiry(self, process_id: str, expires_at: str) -> None:
        """Enforce an absolute expiry after host restart as well."""

    def execute(self, configuration: dict) -> ProcessResult:
        """Run a synchronous task under host security policy."""

    def execute_idempotent(self, configuration: dict, idempotency_key: str) -> ProcessResult:
        """Run an awaited task with durable host-side idempotency."""


class DurableRunPort(RunPort):
    """RunPort coordinating a durable registry and host process backend.

    This adapter owns workflow idempotency and lifecycle persistence. All OS
    process creation, inspection, output capture, and process-tree termination
    remain delegated to the host backend.
    """

    def __init__(
        self,
        registry: SQLiteProcessRegistry,
        backend: HostProcessBackend,
        *,
        max_process_lifetime_seconds: float,
    ) -> None:
        if (
            isinstance(max_process_lifetime_seconds, bool)
            or not isinstance(max_process_lifetime_seconds, (int, float))
            or max_process_lifetime_seconds <= 0
        ):
            raise ValueError("max_process_lifetime_seconds must be positive")
        self._registry = registry
        self._backend = backend
        self._max_lifetime = float(max_process_lifetime_seconds)

    def execute(self, configuration: dict) -> ProcessResult:
        return self._backend.execute(configuration)

    def execute_idempotent(self, configuration: dict, idempotency_key: str) -> ProcessResult:
        return self._backend.execute_idempotent(configuration, idempotency_key)

    def start(self, configuration: dict, idempotency_key: str) -> ProcessHandle:
        # The engine's stable key format is "{runId}:{taskPath}".
        run_id, separator, _ = idempotency_key.partition(":")
        if not separator or not run_id:
            raise ValueError("idempotency_key must begin with a non-empty run ID")
        record, newly_reserved = self._registry.reserve_start(
            run_id, idempotency_key, max_lifetime_seconds=self._max_lifetime
        )
        if record.status in {"completed", "failed", "expired", "missing", "cancelled"}:
            if record.process_id is None:
                raise RuntimeError(f"process reservation is already {record.status}")
            return ProcessHandle(record.process_id)

        process_id = record.process_id
        if process_id is None:
            # Reconcile first, even for a new reservation. This closes the
            # spawn-before-attach crash window without blindly relaunching.
            process_id = self._backend.find_by_key(run_id, idempotency_key)
            if process_id is None:
                if not newly_reserved:
                    raise RuntimeError(
                        "ambiguous process start: host backend cannot recover the existing "
                        "reservation; refusing duplicate launch"
                    )
                process_id = self._backend.start(
                    configuration,
                    run_id=run_id,
                    idempotency_key=idempotency_key,
                    expires_at=record.expires_at,
                )
            record = self._registry.attach_process(run_id, idempotency_key, process_id)
        self._backend.set_expiry(record.process_id or process_id, record.expires_at)
        return ProcessHandle(record.process_id or process_id)

    def get_result(self, process_id: str) -> ProcessResult | None:
        state = self.get_status(process_id)
        if state.status == "completed":
            return state.result
        if state.status == "running":
            return None
        raise RuntimeError(state.error or f"process {process_id} is {state.status}")

    def get_status(self, process_id: str) -> ProcessStatus:
        record = self._registry.get(process_id)
        if record is None:
            return ProcessStatus("missing", error="process is not registered")
        if record.status == "completed":
            return ProcessStatus("completed", result=_to_result(record.result))
        if record.status in {"failed", "expired", "missing"}:
            return ProcessStatus(record.status, error=record.error)
        if record.status == "cancelled":
            return ProcessStatus("failed", error=record.error or "process was cancelled")

        observed = self._backend.status(process_id)
        if observed.status == "running":
            return observed
        if observed.status == "completed":
            if observed.result is None:
                raise RuntimeError("host backend reported completed without a result")
            self._registry.transition(process_id, "completed", result=_result_dict(observed.result))
            return observed
        if observed.status in {"failed", "expired", "missing"}:
            self._registry.transition(process_id, observed.status, error=observed.error)
            return observed
        raise RuntimeError(f"host backend returned unsupported process state {observed.status!r}")

    def set_expiry(self, process_id: str, expires_at: str) -> None:
        record = self._registry.get(process_id)
        if record is None:
            raise KeyError(f"unknown process {process_id!r}")
        if record.status not in {"starting", "running"}:
            return
        updated = self._registry.shorten_expiry(process_id, expires_at)
        self._backend.set_expiry(process_id, updated.expires_at)

    def cleanup_orphans(self, run_id: str, active_idempotency_keys: set[str]) -> None:
        for record in self._registry.list_orphans(run_id, active_idempotency_keys):
            process_id = record.process_id
            if process_id is None:
                process_id = self._backend.find_by_key(run_id, record.idempotency_key)
                if process_id is None:
                    # An unbound start is ambiguous. Keep its reservation for
                    # later reconciliation; never assume it is safe to relaunch.
                    continue
                record = self._registry.attach_process(run_id, record.idempotency_key, process_id)
            self._backend.terminate(process_id, "workflow checkpoint no longer owns process")
            self._registry.transition(
                process_id, "cancelled", error="orphaned workflow process"
            )

    def cancel_run(self, run_id: str, reason: str) -> None:
        for record in self._registry.list_run(run_id):
            if record.status not in {"starting", "running"}:
                continue
            process_id = record.process_id
            if process_id is None:
                process_id = self._backend.find_by_key(run_id, record.idempotency_key)
                if process_id is None:
                    continue
                record = self._registry.attach_process(run_id, record.idempotency_key, process_id)
            self._backend.terminate(process_id, reason)
            self._registry.transition(process_id, "cancelled", error=reason)


def _result_dict(result: ProcessResult) -> dict[str, object]:
    return {"stdout": result.stdout, "stderr": result.stderr, "code": result.code}


def _to_result(result: dict | None) -> ProcessResult:
    if not isinstance(result, dict):
        raise RuntimeError("completed process is missing its persisted result")
    return ProcessResult(stdout=result["stdout"], stderr=result["stderr"], code=result["code"])
