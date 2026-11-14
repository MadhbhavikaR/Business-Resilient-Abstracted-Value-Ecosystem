"""Strategy that runs a command through the command port."""

from __future__ import annotations

from typing import Any

from workflows.kernel.workflows_run_event_type import RunEventType
from workflows.workflow.workflows_command_port import CommandPort
from workflows.workflow.workflows_eventing_step_handler import EventingStepHandler
from workflows.workflow.workflows_operation_kind import OperationKind
from workflows.workflow.workflows_step_arguments import optional_object, required_text
from workflows.workflow.workflows_step_call import StepCall
from workflows.workflow.workflows_step_environment import StepEnvironment


class CommandStepHandler(EventingStepHandler):
    """Runs the command named in ``command`` with the object in ``arguments``.

    Args:
        port: Port that executes commands.
    """

    requested_event = RunEventType.COMMAND_REQUESTED.value
    completed_event = RunEventType.COMMAND_COMPLETED.value
    failed_event = RunEventType.COMMAND_FAILED.value

    def __init__(self, port: CommandPort) -> None:
        self._port = port

    @property
    def kind(self) -> OperationKind:
        """Return the command operation kind."""
        return OperationKind.COMMAND

    def execute(self, call: StepCall, env: StepEnvironment) -> dict[str, Any]:
        """Execute the named command with its arguments."""
        command = required_text(call, "command")
        arguments = optional_object(call, "arguments") or {}
        return self._port.execute(command, arguments)
