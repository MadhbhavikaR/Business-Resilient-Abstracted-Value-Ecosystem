"""Screen-local model for notifications view state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NotificationsScreenModel:
    """Notifications screen state passed across screen/controller/service layers."""

    page_index: int = 0
    page_size: int = 1
    search_query: str = ""
    sort_mode: str = "received_desc"
    selected_id: str = ""
    table_mode: str = "row"
    selected_column: int = 0
