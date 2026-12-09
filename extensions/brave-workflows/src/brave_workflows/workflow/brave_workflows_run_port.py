"""Host adapter for Serverless Workflow run tasks."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessHandle:
    """Stable host identifier for a process that runs outside the workflow."""

    process_id: str


@dataclass(frozen=True)
class ProcessResult:
    """Result returned by an awaited script, shell, container, or sub-workflow."""

    stdout: str = ""
    stderr: str = ""
    code: int = 0


@dataclass(frozen=True)
class ProcessStatus:
    """Authoritative lifecycle snapshot for a host-managed asynchronous process.

    status is one of running, completed, failed, expired, or missing. A
    completed process must include result; failed processes may include error.
    Hosts must persist lifecycle transitions so this query is restart-safe.
    """

    status: str
    result: ProcessResult | None = None
    error: str | None = None


class RunPort(ABC):
    """Executes a validated run configuration in a host-controlled environment.

    Implementations own sandboxing, resource limits, image/script policy,
    credential isolation, process lifecycle, and cancellation. The workflow
    engine never invokes an arbitrary shell or container directly.
    """

    @abstractmethod
    def execute(self, configuration: dict) -> ProcessResult:
        """Execute the configured process and return its completed result."""

    def execute_idempotent(self, configuration: dict, idempotency_key: str) -> ProcessResult:
        """Execute an awaited process with a stable key when the host supports it.

        The compatibility default preserves existing adapters but remains
        at-least-once. Hosts must override this method and atomically deduplicate
        keys to prevent duplicate execution after an uncertain dispatch result.
        """
        return self.execute(configuration)

    @abstractmethod
    def start(self, configuration: dict, idempotency_key: str) -> ProcessHandle:
        """Start once for this key and return the same handle on retry.

        The host must persist the key-to-process mapping before it reports
        success. Repeated calls with one key must never launch another process.
        The host must also enforce its configured maximum process lifetime.
        """

    @abstractmethod
    def get_result(self, process_id: str) -> ProcessResult | None:
        """Return the result, or None while the process is running.

        The host must resolve the handle after a workflow process restart.
        An unknown handle must raise an explicit error.
        """

    def get_status(self, process_id: str) -> ProcessStatus:
        """Return a durable lifecycle state for a process handle.

        Compatibility fallback maps the legacy result lookup to running or
        completed. New host adapters should override this method to distinguish
        failed, expired, and missing handles. A missing handle must never be
        reported as running.
        """
        result = self.get_result(process_id)
        if result is None:
            return ProcessStatus("running")
        return ProcessStatus("completed", result=result)

    @abstractmethod
    def set_expiry(self, process_id: str, expires_at: str) -> None:
        """Set an absolute UTC expiry and enforce it when the workflow stops.

        The host must apply a configured maximum lifetime when start creates a
        process. This method can only shorten that lifetime.
        """

    @abstractmethod
    def cleanup_orphans(self, run_id: str, active_idempotency_keys: set[str]) -> None:
        """Terminate processes for this run whose keys are not in the checkpoint.

        The operation must be idempotent. Preserve processes whose start call
        succeeded before the workflow saved the process handle.
        """

    @abstractmethod
    def cancel_run(self, run_id: str, reason: str) -> None:
        """Cancel every process owned by this run, including uncheckpointed starts.

        The operation must be idempotent and resolve processes by run id.
        """
