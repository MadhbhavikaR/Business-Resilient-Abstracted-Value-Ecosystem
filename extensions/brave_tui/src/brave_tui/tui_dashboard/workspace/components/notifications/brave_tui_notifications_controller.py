"""Controller wiring for notifications screen assets."""

from dataclasses import replace
from pathlib import Path

from brave_tui.tui_dashboard.workspace.components.notifications.brave_tui_notifications_model import (
    NotificationsScreenModel,
)


class NotificationsScreenViewController:
    """Controller for notifications state transitions and asset locations."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_notifications.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_notifications.tcss"

    @staticmethod
    def apply_search_query(state: NotificationsScreenModel, query: str) -> NotificationsScreenModel:
        return replace(state, search_query=query.strip().lower(), page_index=0)

    @staticmethod
    def apply_sort_mode(
        state: NotificationsScreenModel,
        sort_mode: str,
    ) -> NotificationsScreenModel:
        return replace(state, sort_mode=sort_mode, page_index=0)

    @staticmethod
    def apply_page_index(
        state: NotificationsScreenModel,
        page_index: int,
    ) -> NotificationsScreenModel:
        return replace(state, page_index=max(0, page_index))

    @staticmethod
    def apply_page_size(
        state: NotificationsScreenModel,
        page_size: int,
    ) -> NotificationsScreenModel:
        return replace(state, page_size=max(1, page_size))

    @staticmethod
    def apply_selected_id(
        state: NotificationsScreenModel,
        selected_id: str,
    ) -> NotificationsScreenModel:
        return replace(state, selected_id=selected_id)

    @staticmethod
    def apply_table_mode(state: NotificationsScreenModel, mode: str) -> NotificationsScreenModel:
        normalized = "cell" if mode == "cell" else "row"
        return replace(state, table_mode=normalized)

    @staticmethod
    def apply_selected_column(
        state: NotificationsScreenModel,
        selected_column: int,
    ) -> NotificationsScreenModel:
        return replace(state, selected_column=max(0, selected_column))
