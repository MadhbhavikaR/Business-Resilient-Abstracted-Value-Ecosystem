"""Host adapter for standard non-HTTP Serverless Workflow call protocols."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind


class StandardCallPort(ABC):
    """Dispatches protocol-specific calls to host-provided implementations.

    Hosts may bind OpenAPI, gRPC, AsyncAPI, A2A, and MCP clients here. The
    workflow engine does not guess transport behavior or credentials.
    """

    @abstractmethod
    def invoke(self, kind: OperationKind, arguments: dict[str, Any]) -> dict[str, Any]:
        """Invoke one protocol call and return its JSON object result."""
