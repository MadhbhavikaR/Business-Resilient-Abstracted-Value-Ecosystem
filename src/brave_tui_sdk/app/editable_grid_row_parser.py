"""Editable-grid row edit context model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class EditContext:
    """Current active cell edit context for the editable grid."""

    row_id: str
    column_key: str
    original_value: str
