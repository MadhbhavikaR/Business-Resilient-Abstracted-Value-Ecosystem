"""Step handler delegating standard protocol calls to the host adapter."""

from __future__ import annotations

from typing import Any

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_standard_call_port import StandardCallPort
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment
from brave_workflows.workflow.brave_workflows_step_handler import StepHandler
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class StandardCallStepHandler(StepHandler):
    """Adapts one standard protocol kind to the configured host call port."""

    def __init__(self, kind: OperationKind, port: StandardCallPort) -> None:
        if kind not in {
            OperationKind.OPENAPI,
            OperationKind.GRPC,
            OperationKind.ASYNCAPI,
            OperationKind.A2A,
            OperationKind.MCP,
        }:
            raise ValueError(f"unsupported standard call kind: {kind.value}")
        self._kind = kind
        self._port = port

    @property
    def kind(self) -> OperationKind:
        """Return the protocol kind served by this adapter."""
        return self._kind

    def handle(self, call: StepCall, env: StepEnvironment) -> dict[str, Any]:
        """Delegate the already-rendered call arguments to the host."""
        output = self._port.invoke(self._kind, call.arguments)
        if not isinstance(output, dict):
            raise WorkflowError(f"{self._kind.value} call adapter must return a JSON object")
        return output
