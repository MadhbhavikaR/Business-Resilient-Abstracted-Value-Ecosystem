"""Routes ``brave://capability/<service>:<method>`` to a peer extension service."""

from __future__ import annotations

import dataclasses
from typing import Any, Callable

from brave_workflows.services.brave_workflows_service_lookup import ServiceLookup
from brave_workflows.workflow.brave_workflows_capability_port import CapabilityPort
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

_SEPARATOR = ":"


class ServiceCapabilityPort(CapabilityPort):
    """Calls a public method on a service that another extension provides.

    The services mapping is read on every call, so services that appear after
    this port is built are still found.

    Args:
        services_source: Returns the current ``service name -> object`` mapping.
    """

    def __init__(self, services_source: Callable[[], ServiceLookup]) -> None:
        self._services_source = services_source

    def invoke(self, capability: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Call ``<service>:<method>`` with the arguments as keyword arguments.

        Raises:
            WorkflowError: If the name is malformed, the service or method is
                missing, the call fails, or the result is not a mapping or dataclass.
        """
        service_name, method_name = self._split(capability)
        method = self._resolve_method(service_name, method_name)
        try:
            result = method(**arguments)
        except Exception as error:
            raise WorkflowError(f"capability '{capability}' failed: {error}") from error
        return self._to_mapping(capability, result)

    @staticmethod
    def _split(capability: str) -> tuple[str, str]:
        service_name, separator, method_name = capability.partition(_SEPARATOR)
        if not separator or not service_name or not method_name:
            raise WorkflowError(f"capability must be '<service>:<method>': {capability!r}")
        return service_name, method_name

    def _resolve_method(self, service_name: str, method_name: str) -> Callable[..., object]:
        services = self._services_source()
        if service_name not in services:
            raise WorkflowError(f"capability service is not available: {service_name!r}")
        if method_name.startswith("_"):
            raise WorkflowError(f"capability method is not public: {method_name!r}")
        method = getattr(services.get(service_name), method_name, None)
        if not callable(method):
            raise WorkflowError(f"capability method not found: {service_name}:{method_name}")
        return method

    @staticmethod
    def _to_mapping(capability: str, result: object) -> dict[str, Any]:
        if isinstance(result, dict):
            return dict(result)
        if dataclasses.is_dataclass(result) and not isinstance(result, type):
            return dataclasses.asdict(result)
        raise WorkflowError(
            f"capability '{capability}' must return a mapping or dataclass, got {type(result).__name__}"
        )
