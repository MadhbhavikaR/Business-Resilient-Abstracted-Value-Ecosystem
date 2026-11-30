"""Template Method base that emits requested, completed, and failed events."""

from __future__ import annotations

from abc import abstractmethod
from typing import Any

from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment
from brave_workflows.workflow.brave_workflows_step_handler import StepHandler
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class EventingStepHandler(StepHandler):
    """Wraps ``execute`` with the event trail of one operation kind.

    Subclasses set the three event names and implement ``execute``.
    """

    requested_event: str = ""
    completed_event: str = ""
    failed_event: str = ""

    def handle(self, call: StepCall, env: StepEnvironment) -> dict[str, Any]:
        """Emit the requested event, run ``execute``, then emit the outcome."""
        source = f"step.{self.kind.value}"
        env.emitter.emit(self.requested_event, source, call.step_name, self._requested_payload(call))
        try:
            output = self.execute(call, env)
        except WorkflowError as error:
            env.emitter.emit(self.failed_event, source, call.step_name, {"message": str(error)})
            raise
        env.emitter.emit(self.completed_event, source, call.step_name, self._completed_payload(output))
        return output

    def _requested_payload(self, call: StepCall) -> dict[str, Any]:
        return {"operation": call.operation.kind.value, "stateName": call.state_name}

    def _completed_payload(self, output: dict[str, Any]) -> dict[str, Any]:
        return {"outputKeys": sorted(output)}

    @abstractmethod
    def execute(self, call: StepCall, env: StepEnvironment) -> dict[str, Any]:
        """Run the operation. Raise WorkflowError on failure."""
