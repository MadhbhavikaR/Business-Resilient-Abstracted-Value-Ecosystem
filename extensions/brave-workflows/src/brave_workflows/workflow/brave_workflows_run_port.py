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


class RunPort(ABC):
    """Executes a validated run configuration in a host-controlled environment.

    Implementations own sandboxing, resource limits, image/script policy,
    credential isolation, process lifecycle, and cancellation. The workflow
    engine never invokes an arbitrary shell or container directly.
    """

    @abstractmethod
    def execute(self, configuration: dict) -> ProcessResult:
        """Execute the configured process and return its completed result."""

    @abstractmethod
    def start(self, configuration: dict, idempotency_key: str) -> ProcessHandle:
        """Start once for this key and return the same handle on retry.

        The host must persist the key-to-process mapping before it reports
        success. Repeated calls with one key must never launch another process.
        """

    @abstractmethod
    def get_result(self, process_id: str) -> ProcessResult | None:
        """Return the result, or None while the process is running.

        The host must resolve the handle after a workflow process restart.
        An unknown handle must raise an explicit error.
        """
