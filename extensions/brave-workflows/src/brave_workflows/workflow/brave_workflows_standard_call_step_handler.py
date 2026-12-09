"""Step handler delegating standard protocol calls to the host adapter."""

from __future__ import annotations

import math
from typing import Any

from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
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
        """Validate the host boundary, delegate the call, and validate its result."""
        if env.cancel_token.is_cancelled:
            raise WorkflowCancelledError("workflow run was cancelled")
        self._validate_json_object(call.arguments, "call arguments")
        if call.idempotency_key is None:
            output = self._port.invoke(self._kind, call.arguments)
        else:
            if not call.idempotency_key.strip():
                raise WorkflowError("call idempotency key must not be empty")
            output = self._port.invoke_idempotent(
                self._kind, call.arguments, call.idempotency_key
            )
        if not isinstance(output, dict):
            raise WorkflowError(f"{self._kind.value} call adapter must return a JSON object")
        self._validate_json_object(output, f"{self._kind.value} call result")
        return output

    @classmethod
    def _validate_json_object(cls, value: Any, context: str) -> None:
        """Reject non-JSON values before they enter the workflow context/checkpoint."""
        if not isinstance(value, dict):
            raise WorkflowError(f"{context} must be a JSON object")
        cls._validate_json_value(value, context, set())

    @classmethod
    def _validate_json_value(cls, value: Any, path: str, ancestors: set[int]) -> None:
        if value is None or isinstance(value, (str, bool, int)):
            return
        if isinstance(value, float):
            if not math.isfinite(value):
                raise WorkflowError(f"{path} contains a non-finite JSON number")
            return
        if isinstance(value, list):
            identity = id(value)
            if identity in ancestors:
                raise WorkflowError(f"{path} contains a circular JSON value")
            ancestors.add(identity)
            try:
                for index, item in enumerate(value):
                    cls._validate_json_value(item, f"{path}[{index}]", ancestors)
            finally:
                ancestors.remove(identity)
            return
        if isinstance(value, dict):
            identity = id(value)
            if identity in ancestors:
                raise WorkflowError(f"{path} contains a circular JSON value")
            ancestors.add(identity)
            try:
                for key, item in value.items():
                    if not isinstance(key, str):
                        raise WorkflowError(f"{path} contains a non-string JSON object key")
                    cls._validate_json_value(item, f"{path}.{key}", ancestors)
            finally:
                ancestors.remove(identity)
            return
        raise WorkflowError(f"{path} contains a non-JSON value of type {type(value).__name__}")
