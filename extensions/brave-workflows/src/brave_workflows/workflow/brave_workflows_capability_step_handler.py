"""Strategy that runs a capability provided by another extension."""

from __future__ import annotations

from typing import Any

from brave_workflows.kernel.brave_workflows_run_event_type import RunEventType
from brave_workflows.workflow.brave_workflows_capability_port import CapabilityPort
from brave_workflows.workflow.brave_workflows_eventing_step_handler import EventingStepHandler
from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment


class CapabilityStepHandler(EventingStepHandler):
    """Delegates the step to the capability port by its operation name.

    Args:
        port: Port that resolves capability names to providers.
    """

    requested_event = RunEventType.CAPABILITY_REQUESTED.value
    completed_event = RunEventType.CAPABILITY_COMPLETED.value
    failed_event = RunEventType.CAPABILITY_FAILED.value

    def __init__(self, port: CapabilityPort) -> None:
        self._port = port

    @property
    def kind(self) -> OperationKind:
        """Return the capability operation kind."""
        return OperationKind.CAPABILITY

    def execute(self, call: StepCall, env: StepEnvironment) -> dict[str, Any]:
        """Invoke the named capability with the resolved arguments."""
        return self._port.invoke(call.operation.name, call.arguments)
