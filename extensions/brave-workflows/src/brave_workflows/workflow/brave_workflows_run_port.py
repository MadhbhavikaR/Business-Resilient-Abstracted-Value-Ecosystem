"""Host adapter for Serverless Workflow run tasks."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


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
