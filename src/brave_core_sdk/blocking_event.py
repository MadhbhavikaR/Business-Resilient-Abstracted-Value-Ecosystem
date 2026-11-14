"""Blocking event value carried by the blocking gate."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BlockingEvent:
    """A request that stops editing until a provider resolves it.

    Args:
        event_id: Unique ID that the resolver uses to close this event.
        kind: Dotted name of the blocking condition, for example ``secrets.locked``.
        reason: Short text that a user sees while the event is open.

    """

    event_id: str
    kind: str
    reason: str
