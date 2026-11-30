"""Edge operator and optional label read from one statement."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanvasEdgeRef:
    """An edge operator as written in one statement.

    Attributes:
        operator: Operator text such as ``-->`` or ``==>``.
        label: Label between pipes, or None.

    """

    operator: str
    label: str | None
