"""Screen-local model for logs view state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LogsScreenModel:
    """Logs screen state passed across screen/controller/service layers."""

    page_index: int = 0
    page_size: int = 1
    search_query: str = ""
    sort_mode: str = "timestamp_desc"
    detail_mode: bool = False
