"""Regression tests for the workflow capability port with the real service registry."""

from __future__ import annotations

import pytest

from brave.engine.services import ServiceRegistry
from brave_workflows.services.brave_workflows_service_capability_port import ServiceCapabilityPort
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class _EchoService:
    def echo(self, value: str) -> dict[str, str]:
        return {"value": value}


def _port_with(registry: ServiceRegistry) -> ServiceCapabilityPort:
    return ServiceCapabilityPort(lambda: registry)


def test_invokes_method_on_service_held_by_real_registry() -> None:
    registry = ServiceRegistry()
    registry.add("echo.svc", _EchoService())

    result = _port_with(registry).invoke("echo.svc:echo", {"value": "hi"})

    assert result == {"value": "hi"}


def test_unknown_service_raises_workflow_error() -> None:
    port = _port_with(ServiceRegistry())

    with pytest.raises(WorkflowError, match="capability service is not available"):
        port.invoke("missing:echo", {})


def test_missing_method_raises_workflow_error() -> None:
    registry = ServiceRegistry()
    registry.add("echo.svc", _EchoService())

    with pytest.raises(WorkflowError, match="capability method not found"):
        _port_with(registry).invoke("echo.svc:absent", {})
