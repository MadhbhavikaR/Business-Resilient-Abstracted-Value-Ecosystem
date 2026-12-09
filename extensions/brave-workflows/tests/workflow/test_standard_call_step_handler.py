"""Host protocol adapter boundary tests."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from brave_workflows.kernel.brave_workflows_cancel_token import CancelToken
from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_standard_call_port import StandardCallPort
from brave_workflows.workflow.brave_workflows_standard_call_step_handler import StandardCallStepHandler
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_operation_reference import OperationReference
from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class _Port(StandardCallPort):
    def __init__(self, result: Any) -> None:
        self.result = result
        self.calls: list[tuple[OperationKind, dict[str, Any]]] = []

    def invoke(self, kind: OperationKind, arguments: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((kind, arguments))
        return self.result


def _call(arguments: dict[str, Any]) -> StepCall:
    return StepCall(
        step_name="invoke",
        state_name="invoke",
        operation=OperationReference(OperationKind.OPENAPI),
        arguments=arguments,
    )


def _environment(token: CancelToken | None = None) -> SimpleNamespace:
    return SimpleNamespace(cancel_token=token or CancelToken())


def test_standard_call_delegates_valid_json_and_returns_object() -> None:
    port = _Port({"result": [1, True, None]})
    handler = StandardCallStepHandler(OperationKind.OPENAPI, port)

    result = handler.handle(_call({"path": "/items", "query": {"page": 1}}), _environment())

    assert result == {"result": [1, True, None]}
    assert port.calls == [(OperationKind.OPENAPI, {"path": "/items", "query": {"page": 1}})]


def test_standard_call_does_not_invoke_host_after_cancellation() -> None:
    port = _Port({"ok": True})
    handler = StandardCallStepHandler(OperationKind.MCP, port)
    token = CancelToken()
    token.cancel()

    with pytest.raises(WorkflowCancelledError):
        handler.handle(_call({}), _environment(token))

    assert port.calls == []


@pytest.mark.parametrize(
    "arguments",
    [
        {"value": float("nan")},
        {"value": float("inf")},
        {"value": {1: "non-string key"}},
        {"value": object()},
    ],
)
def test_standard_call_rejects_non_json_arguments_before_invocation(arguments) -> None:
    port = _Port({"ok": True})
    handler = StandardCallStepHandler(OperationKind.GRPC, port)

    with pytest.raises(WorkflowError, match="call arguments"):
        handler.handle(_call(arguments), _environment())

    assert port.calls == []


@pytest.mark.parametrize("result", [{"value": float("nan")}, {"value": object()}, [1, 2]])
def test_standard_call_rejects_non_json_or_non_object_host_results(result) -> None:
    port = _Port(result)
    handler = StandardCallStepHandler(OperationKind.A2A, port)

    with pytest.raises(WorkflowError):
        handler.handle(_call({}), _environment())


def test_standard_call_rejects_circular_host_result() -> None:
    result: dict[str, Any] = {}
    result["self"] = result
    handler = StandardCallStepHandler(OperationKind.ASYNCAPI, _Port(result))

    with pytest.raises(WorkflowError, match="circular JSON value"):
        handler.handle(_call({}), _environment())


class _IdempotentPort(_Port):
    def __init__(self, result: Any) -> None:
        super().__init__(result)
        self.idempotent_calls: list[tuple[OperationKind, dict[str, Any], str]] = []

    def invoke_idempotent(
        self, kind: OperationKind, arguments: dict[str, Any], idempotency_key: str
    ) -> dict[str, Any]:
        self.idempotent_calls.append((kind, arguments, idempotency_key))
        return self.result


def test_standard_call_passes_stable_idempotency_key_to_host_adapter() -> None:
    port = _IdempotentPort({"ok": True})
    handler = StandardCallStepHandler(OperationKind.OPENAPI, port)
    call = StepCall(
        step_name="invoke",
        state_name="invoke",
        operation=OperationReference(OperationKind.OPENAPI),
        arguments={"value": 7},
        idempotency_key="run-123:0/do/1",
    )

    assert handler.handle(call, _environment()) == {"ok": True}
    assert port.idempotent_calls == [
        (OperationKind.OPENAPI, {"value": 7}, "run-123:0/do/1")
    ]
    assert port.calls == []


def test_standard_call_rejects_blank_idempotency_key_before_invocation() -> None:
    port = _IdempotentPort({"ok": True})
    handler = StandardCallStepHandler(OperationKind.OPENAPI, port)
    call = StepCall(
        step_name="invoke",
        state_name="invoke",
        operation=OperationReference(OperationKind.OPENAPI),
        arguments={},
        idempotency_key="  ",
    )

    with pytest.raises(WorkflowError, match="idempotency key"):
        handler.handle(call, _environment())

    assert port.idempotent_calls == []
    assert port.calls == []
