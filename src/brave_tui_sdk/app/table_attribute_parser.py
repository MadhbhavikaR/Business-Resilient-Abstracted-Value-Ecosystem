"""Table attribute contract model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TableColumn:
    """One table column definition."""

    key: str
    label: str
    fmt: str = "text"
    sortable: bool = False
