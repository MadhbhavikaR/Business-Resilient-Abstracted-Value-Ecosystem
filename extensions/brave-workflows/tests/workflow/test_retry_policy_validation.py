"""Validation tests for retry policy delay calculations."""

import pytest

from brave_workflows.workflow.brave_workflows_task_tree_executor import WorkflowTaskExecutor
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


@pytest.mark.parametrize("retry_number", [0, -1, True, 1.5])
def test_retry_delay_requires_a_positive_integer_attempt(retry_number) -> None:
    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="positive integer"):
        executor._retry_delay({"delay": {"seconds": 1}}, retry_number)


@pytest.mark.parametrize(
    "delay",
    [
        {"seconds": -1},
        {"seconds": float("inf")},
        {"seconds": float("nan")},
    ],
)
def test_retry_delay_rejects_negative_or_non_finite_base_delay(delay) -> None:
    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="non-negative integer"):
        executor._retry_delay({"delay": delay}, 1)


@pytest.mark.parametrize(
    "jitter",
    [
        {"from": {"seconds": -1}, "to": {"seconds": 1}},
        {"from": {"seconds": 0}, "to": {"seconds": float("inf")}},
    ],
)
def test_retry_delay_rejects_negative_or_non_finite_jitter(jitter) -> None:
    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="non-negative integer"):
        executor._retry_delay(
            {"delay": {"seconds": 1}, "jitter": jitter},
            1,
        )


def test_retry_delay_rejects_exponential_overflow() -> None:
    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="supported duration"):
        executor._retry_delay(
            {
                "delay": {"seconds": 1},
                "backoff": {"exponential": {}},
            },
            1026,
        )


def test_duration_rejects_values_outside_finite_float_range() -> None:
    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="supported duration"):
        executor._duration_seconds({"seconds": 10**400})


@pytest.mark.parametrize("duration", ["P1.5Y2M", "P1W2D"])
def test_iso_duration_rejects_invalid_fractional_and_week_combinations(duration) -> None:
    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError):
        executor._duration_seconds(duration)


def test_iso_duration_rejects_calendar_overflow() -> None:
    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="calendar duration"):
        executor._duration_seconds("P999999999999999999Y")


def test_iso_duration_accepts_fractional_smallest_unit() -> None:
    executor = object.__new__(WorkflowTaskExecutor)

    assert executor._duration_seconds("PT1.5S") == pytest.approx(1.5)
