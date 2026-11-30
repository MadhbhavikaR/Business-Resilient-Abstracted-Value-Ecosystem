"""Lifecycle states of a workflow run."""

from __future__ import annotations

from enum import Enum


class RunStatus(str, Enum):
    """Lifecycle state of one workflow run.

    Attributes:
        PENDING: The run is created but not started.
        RUNNING: The run executes steps.
        SUCCEEDED: The run reached an end state without failure.
        FAILED: The run stopped because a step or policy failed.
        CANCELLED: The run stopped because a caller requested cancellation.
        TIMED_OUT: The run stopped because a harness call exceeded its time limit.
    """

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
