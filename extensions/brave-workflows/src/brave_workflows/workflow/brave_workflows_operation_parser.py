"""Parses ``brave://`` operation URIs into operation references."""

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


class OperationParser:
    """Turns an operation string into an OperationReference.

    Supported forms are ``brave://capability/<name>``, ``brave://command``,
    ``brave://harness/invoke``, and ``brave://validate/json-schema``.
    """

    def parse(self, operation: str) -> OperationReference:
        """Return the reference for an operation string.

        Raises:
            WorkflowError: If the operation is not supported.
        """
        if not operation.startswith(_SCHEME):
            raise WorkflowError(f"unsupported operation scheme: {operation!r}")
        path = operation[len(_SCHEME) :].strip("/")
        if path.startswith(_CAPABILITY_PREFIX):
            name = path[len(_CAPABILITY_PREFIX) :]
            if not name:
                raise WorkflowError(f"capability operation has no name: {operation!r}")
            return OperationReference(OperationKind.CAPABILITY, name)
        kind = _FIXED_OPERATIONS.get(path)
        if kind is None:
            raise WorkflowError(f"unsupported operation: {operation!r}")
        return OperationReference(kind)
