"""Parses Serverless Workflow call targets and BRAVE operation URIs."""

from __future__ import annotations

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_operation_reference import OperationReference
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

_SCHEME = "brave://"
_FIXED_OPERATIONS = {
    "command": OperationKind.COMMAND,
    "harness/invoke": OperationKind.HARNESS,
    "validate/json-schema": OperationKind.VALIDATE,
}
_CAPABILITY_PREFIX = "capability/"
_STANDARD_CALLS = {
    "http": OperationKind.HTTP,
    "openapi": OperationKind.OPENAPI,
    "grpc": OperationKind.GRPC,
    "asyncapi": OperationKind.ASYNCAPI,
    "a2a": OperationKind.A2A,
    "mcp": OperationKind.MCP,
}


class OperationParser:
    """Parse standard specification call names or registered BRAVE URIs."""

    def parse(self, operation: str) -> OperationReference:
        """Return the reference for a standard call target or BRAVE URI."""
        target = operation.strip()
        standard_kind = _STANDARD_CALLS.get(target)
        if standard_kind is not None:
            return OperationReference(standard_kind)
        if not target.startswith(_SCHEME):
            raise WorkflowError(f"unsupported call target: {operation!r}")
        path = target[len(_SCHEME) :].strip("/")
        if path.startswith(_CAPABILITY_PREFIX):
            name = path[len(_CAPABILITY_PREFIX) :]
            if not name:
                raise WorkflowError(f"capability operation has no name: {operation!r}")
            return OperationReference(OperationKind.CAPABILITY, name)
        kind = _FIXED_OPERATIONS.get(path)
        if kind is None:
            raise WorkflowError(f"unsupported BRAVE operation: {operation!r}")
        return OperationReference(kind)
