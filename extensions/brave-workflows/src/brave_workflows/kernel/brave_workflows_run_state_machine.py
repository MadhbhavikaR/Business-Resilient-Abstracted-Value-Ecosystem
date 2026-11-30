"""Deterministic state machine for workflow run status."""

from __future__ import annotations

from brave_workflows.kernel.brave_workflows_illegal_run_transition_error import IllegalRunTransitionError
from brave_workflows.kernel.brave_workflows_run_status import RunStatus

_ALLOWED: dict[RunStatus, frozenset[RunStatus]] = {
    RunStatus.PENDING: frozenset({RunStatus.RUNNING, RunStatus.CANCELLED}),
    RunStatus.RUNNING: frozenset(
        {
            RunStatus.SUCCEEDED,
            RunStatus.FAILED,
            RunStatus.CANCELLED,
            RunStatus.TIMED_OUT,
        }
    ),
    RunStatus.SUCCEEDED: frozenset(),
    RunStatus.FAILED: frozenset(),
    RunStatus.CANCELLED: frozenset(),
    RunStatus.TIMED_OUT: frozenset(),
}


class RunStateMachine:
    """Holds the status of one run and enforces the allowed transitions.

    Args:
        initial: The starting status. Defaults to PENDING.
    """

    def __init__(self, initial: RunStatus = RunStatus.PENDING) -> None:
        self._status = initial

    @property
    def status(self) -> RunStatus:
        """Return the current run status."""
        return self._status

    def transition_to(self, target: RunStatus) -> None:
        """Move the run to a new status.

        Args:
            target: The status to enter.

        Raises:
            IllegalRunTransitionError: If the transition is not allowed.
        """
        if target not in _ALLOWED[self._status]:
            raise IllegalRunTransitionError(self._status, target)
        self._status = target
