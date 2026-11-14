"""Screen-local model for help popup state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HelpScreenModel:
    """Help screen state passed across screen/controller/service layers."""

    selected_topic: str = ""
    search_query: str = ""
    page_index: int = 0
