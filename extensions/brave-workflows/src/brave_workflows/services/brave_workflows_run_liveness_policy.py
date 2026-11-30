"""Decides whether a checkpointed run may resume without a live owner."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from brave_workflows.kernel.brave_workflows_run_status import RunStatus


class RunLivenessPolicy:
    """Blocks resume of a running run whose heartbeat is still fresh.

    A checkpoint with status ``running`` and a recent heartbeat may belong to a
    live process. A heartbeat older than the stale limit marks the run as
    abandoned, so it can resume. Runs in any other status can always resume.

    Args:
        stale_after_seconds: Heartbeat age, in seconds, after which a running run
            counts as abandoned.
    """

    def __init__(self, stale_after_seconds: float) -> None:
        self._stale_after_seconds = stale_after_seconds

    def check_resumable(self, run_id: str, checkpoint: dict[str, Any], now_iso: str) -> None:
        """Raise ``ValueError`` when the run may still have a live owner.

        Raises:
            ValueError: If the run is running without a heartbeat, or its heartbeat
                is younger than the stale limit.
        """
        if RunStatus(checkpoint.get("status")) is not RunStatus.RUNNING:
            return
        heartbeat = checkpoint.get("heartbeatAt")
        if not isinstance(heartbeat, str):
            raise ValueError(
                f"run {run_id!r} is marked running but has no heartbeat. fix: rerun the workflow"
            )
        age = (_parse(now_iso) - _parse(heartbeat)).total_seconds()
        if age < self._stale_after_seconds:
            raise ValueError(
                f"run {run_id!r} may still be running (last heartbeat {age:.0f} s ago, "
                f"stale limit {self._stale_after_seconds:.0f} s). fix: stop the process "
                "that owns the run, or wait until the run is stale"
            )


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value)
