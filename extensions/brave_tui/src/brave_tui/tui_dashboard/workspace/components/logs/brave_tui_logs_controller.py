"""Controller wiring for logs screen assets."""

from dataclasses import replace
from pathlib import Path

from brave_tui.tui_dashboard.workspace.components.logs.brave_tui_logs_model import LogsScreenModel


class LogsScreenViewController:
    """Controller for logs screen state transitions and asset locations."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_logs.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_logs.tcss"

    @staticmethod
    def apply_search_query(state: LogsScreenModel, query: str) -> LogsScreenModel:
        return replace(state, search_query=query.strip().lower(), page_index=0)

    @staticmethod
    def apply_sort_mode(state: LogsScreenModel, sort_mode: str) -> LogsScreenModel:
        return replace(state, sort_mode=sort_mode, page_index=0)

    @staticmethod
    def apply_page_index(state: LogsScreenModel, page_index: int) -> LogsScreenModel:
        return replace(state, page_index=max(0, page_index))

    @staticmethod
    def toggle_detail_mode(state: LogsScreenModel) -> LogsScreenModel:
        return replace(state, detail_mode=not state.detail_mode, page_index=0)

    @staticmethod
    def apply_page_size(state: LogsScreenModel, page_size: int) -> LogsScreenModel:
        return replace(state, page_size=max(1, page_size))
