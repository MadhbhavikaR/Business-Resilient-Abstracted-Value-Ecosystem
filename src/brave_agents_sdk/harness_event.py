"""Portable event emitted by a harness during a run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from brave_agents_sdk.harness_event_kind import HarnessEventKind


@dataclass(frozen=True)
class HarnessEvent:
    """One streamed event from a harness.

    Attributes:
        kind: Portable event kind.
        text: Text fragment for TEXT_DELTA events, or empty text.
        raw: Native record, kept for diagnostics. Not part of the contract.
    """

    kind: HarnessEventKind
    text: str = ""
    raw: dict[str, Any] | None = None
