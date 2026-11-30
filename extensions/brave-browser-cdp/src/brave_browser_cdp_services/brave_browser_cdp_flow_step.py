"""One step of a capture flow script."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FlowStep:
    """A validated flow step. Unused fields keep their empty defaults."""

    number: int
    action: str
    url: str = ""
    selector: str = ""
    value: str = ""
    seconds: float = 0.0
