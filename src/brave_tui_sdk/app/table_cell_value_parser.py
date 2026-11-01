"""Table row value contract model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TableRow:
    """One stable row with identity and values by column key."""

    row_id: str
    values: dict[str, str]
