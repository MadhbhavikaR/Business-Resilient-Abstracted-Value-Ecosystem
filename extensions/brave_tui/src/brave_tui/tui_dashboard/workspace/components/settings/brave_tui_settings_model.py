"""Screen-local model for settings editor state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SettingsScreenModel:
    """Settings screen state passed across screen/controller/service layers."""

    selected_key: str = ""
    page_index: int = 0
    page_size: int = 25
    search_query: str = ""
