"""Default limits applied to harness steps."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HarnessStepPolicy:
    """Defaults for harness steps. Arguments in a workflow may override them.

    Attributes:
        default_harness: Harness name used when a step names none.
        timeout_seconds: Wall-clock limit for one invocation.
        max_attempts: Maximum AI attempts for one step, including corrections.
    """

    default_harness: str
    timeout_seconds: float
    max_attempts: int
