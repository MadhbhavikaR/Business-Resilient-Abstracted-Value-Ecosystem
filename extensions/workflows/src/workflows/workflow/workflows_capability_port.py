"""Port for calling named capabilities that other extensions provide."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CapabilityPort(ABC):
    """Calls one named capability and returns its result as a JSON object."""

    @abstractmethod
    def invoke(self, capability: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a capability.

        Args:
            capability: Capability name, such as ``repository.diff``.
            arguments: JSON object with the capability inputs.

        Returns:
            JSON object with the capability output.

        Raises:
            WorkflowStepError: If the capability is missing or fails.
        """
