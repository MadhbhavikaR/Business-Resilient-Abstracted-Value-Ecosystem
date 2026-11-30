"""Error raised for a run status change that the state machine forbids."""

from __future__ import annotations

from brave_workflows.kernel.brave_workflows_run_status import RunStatus


class IllegalRunTransitionError(RuntimeError):
    """Signals a forbidden run status transition.

    Args:
        current: The status before the attempted transition.
        target: The requested status.
    """

    def __init__(self, current: RunStatus, target: RunStatus) -> None:
        super().__init__(f"illegal run transition: {current.value} -> {target.value}")
        self.current = current
        self.target = target
