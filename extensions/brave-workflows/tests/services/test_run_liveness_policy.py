"""Resume liveness: a running run resumes only after its heartbeat is stale."""

import pytest
from brave_workflows.services.brave_workflows_run_liveness_policy import RunLivenessPolicy

_NOW = "2026-11-11T12:00:00+00:00"


def _checkpoint(status: str, heartbeat: str | None) -> dict:
    checkpoint: dict = {"runId": "run-1", "status": status}
    if heartbeat is not None:
        checkpoint["heartbeatAt"] = heartbeat
    return checkpoint


def test_fresh_heartbeat_blocks_resume() -> None:
    policy = RunLivenessPolicy(stale_after_seconds=1800)

    with pytest.raises(ValueError, match="may still be running"):
        policy.check_resumable("run-1", _checkpoint("running", "2026-11-11T11:59:00+00:00"), _NOW)


def test_stale_heartbeat_allows_resume() -> None:
    policy = RunLivenessPolicy(stale_after_seconds=1800)

    policy.check_resumable("run-1", _checkpoint("running", "2026-11-11T11:00:00+00:00"), _NOW)


def test_heartbeat_exactly_at_limit_allows_resume() -> None:
    policy = RunLivenessPolicy(stale_after_seconds=60)

    policy.check_resumable("run-1", _checkpoint("running", "2026-11-11T11:59:00+00:00"), _NOW)


def test_running_run_without_heartbeat_is_rejected_with_fix() -> None:
    policy = RunLivenessPolicy(stale_after_seconds=1800)

    with pytest.raises(ValueError, match="no heartbeat. fix:"):
        policy.check_resumable("run-1", _checkpoint("running", None), _NOW)


@pytest.mark.parametrize("status", ["failed", "timed_out", "cancelled"])
def test_stopped_runs_resume_without_liveness_check(status: str) -> None:
    policy = RunLivenessPolicy(stale_after_seconds=1800)

    policy.check_resumable("run-1", _checkpoint(status, "2026-11-11T11:59:59+00:00"), _NOW)
