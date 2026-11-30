"""Command port for runs that have no command host, such as headless CLI runs."""

from __future__ import annotations

from typing import Any

from brave_workflows.workflow.brave_workflows_command_port import CommandPort
from brave_workflows.workflow.brave_workflows_workflow_step_error import WorkflowStepError


class UnavailableCommandPort(CommandPort):
    """Fails every command with a clear reason. It never returns a fake result."""

    def execute(self, command: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Raise because no command host is wired to this run."""
        raise WorkflowStepError(f"command '{command}' cannot run: no command host is attached to this run")
