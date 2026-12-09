"""Host adapter for standard non-HTTP Serverless Workflow call protocols."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind


class StandardCallPort(ABC):
    """Dispatches protocol-specific calls to host-provided implementations.

    Hosts may bind OpenAPI, gRPC, AsyncAPI, A2A, and MCP clients here. The
    workflow engine does not guess transport behavior or credentials.

    The idempotent entry point is additive: existing adapters remain compatible,
    but adapters that only implement :meth:`invoke` retain at-least-once
    behavior across a crash after remote success and before checkpoint commit.
    """

    @abstractmethod
    def invoke(self, kind: OperationKind, arguments: dict[str, Any]) -> dict[str, Any]:
        """Invoke one protocol call and return its JSON object result."""

    def invoke_idempotent(
        self,
        kind: OperationKind,
        arguments: dict[str, Any],
        idempotency_key: str,
    ) -> dict[str, Any]:
        """Invoke with a stable logical-operation key when the host supports it.

        Override this method to atomically deduplicate repeated dispatches using
        `idempotency_key` and return the original result. The compatibility
        default delegates to :meth:`invoke` and therefore does not close the
        side-effect/checkpoint crash window.
        """
        if not idempotency_key:
            raise ValueError("idempotency_key must not be empty")
        return self.invoke(kind, arguments)
