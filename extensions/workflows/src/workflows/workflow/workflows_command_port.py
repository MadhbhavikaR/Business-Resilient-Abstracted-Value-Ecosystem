"""Port for running commands through the command host."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CommandPort(ABC):
    """Runs one command and returns its result as a JSON object."""

    @abstractmethod
    def execute(self, command: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a command.

        Args:
            command: Command name in the command host, such as ``terminal.execute``.
            arguments: JSON object with the command inputs.

        Returns:
            JSON object with the command output.

        Raises:
            WorkflowStepError: If the command cannot run or fails.
        """
