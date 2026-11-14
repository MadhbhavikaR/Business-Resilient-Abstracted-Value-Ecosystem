"""Final result of one harness invocation."""

from __future__ import annotations

from dataclasses import dataclass

from brave_agents_sdk.harness_status import HarnessStatus


@dataclass(frozen=True)
class HarnessOutcome:
    """Result returned by a harness adapter.

    Attributes:
        status: Terminal state of the invocation.
        text: Final answer text. Empty when the invocation did not complete.
        error_message: Reason for a non-completed status, or an empty string.
    """

    status: HarnessStatus
    text: str = ""
    error_message: str = ""
