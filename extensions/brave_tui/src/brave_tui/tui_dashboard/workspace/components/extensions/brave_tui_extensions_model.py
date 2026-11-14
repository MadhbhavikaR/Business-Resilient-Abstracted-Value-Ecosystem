"""Screen-local model for extensions list state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ExtensionsScreenModel:
    """Extensions screen state passed across screen/controller/service layers."""

    selected_extension: str = ""
    source_count: int = 0
    editing_row: int = -1
    editing_column: int = -1
    editing_field: str = ""
