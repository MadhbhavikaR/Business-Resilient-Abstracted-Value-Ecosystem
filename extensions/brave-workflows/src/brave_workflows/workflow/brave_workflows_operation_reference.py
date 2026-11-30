"""Parsed form of a function operation URI."""

from __future__ import annotations

from dataclasses import dataclass

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind


@dataclass(frozen=True)
class OperationReference:
    """Kind and optional name of one operation.

    Attributes:
        kind: Operation category.
        name: Capability name for CAPABILITY operations. Empty otherwise.
    """

    kind: OperationKind
    name: str = ""
