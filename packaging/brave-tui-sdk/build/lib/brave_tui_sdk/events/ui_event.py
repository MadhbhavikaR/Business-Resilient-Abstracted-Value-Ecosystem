"""Immutable normalized UI event."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class UIEvent:
    """A named UI event emitted by a registered component."""

    name: str
    element_id: str | None
    value: str | None = None
