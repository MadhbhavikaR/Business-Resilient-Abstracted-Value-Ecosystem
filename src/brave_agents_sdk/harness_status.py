"""Terminal states of one harness invocation."""

from __future__ import annotations

from enum import Enum


class HarnessStatus(str, Enum):
    """Final state of a harness invocation.

    Attributes:
        COMPLETED: The harness returned a final answer.
        FAILED: The harness reported an error or exited with an error.
        CANCELLED: The caller cancelled the invocation.
        TIMED_OUT: The invocation passed its time limit.
    """

    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
