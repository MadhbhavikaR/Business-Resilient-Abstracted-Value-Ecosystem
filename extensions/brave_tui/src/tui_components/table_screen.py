"""Shared table-screen scaffold for paginated modal views."""

from __future__ import annotations

from textual.widgets import DataTable
from tui_components.feedback import update_static_text
from tui_components.navigation import (
    clamp_page_index,
    next_page_index,
    pagination_label,
    previous_page_index,
)
from tui_components.tables import ExtensionListTable
from tui_models.pagination_state import PaginationState


class TableScreenScaffold:
    """Reusable helpers for paginated DataTable modal screens."""

    _auto_page_size: bool
    _page_size: int
    _page_index: int

    def configure_screen_table(
        self,
        table_id: str,
        *,
        cursor_type: str,
        columns: tuple[str, ...],
    ) -> DataTable:
        """Configure one DataTable with shared shell defaults."""
        table = self._table_for(table_id)
        ExtensionListTable.configure_table(
            table, cursor_type=cursor_type, columns=columns
        )
        return table

    def sync_page_size_to_table(self, table_id: str) -> bool:
        """Sync page size from current table height when auto page size is enabled."""
        if not self._auto_page_size:
            return False

        table = self._table_for(table_id)
        visible_rows = ExtensionListTable.visible_table_rows(
            table, fallback=self._page_size
        )
        next_page_size = self._normalized_page_size(visible_rows)
        if next_page_size == self._page_size:
            return False

        self._page_size = next_page_size
        self._set_clamped_page_index(self._page_index)
        return True

    def move_next_page(self) -> bool:
        """Move to next page if possible, returning whether index changed."""
        return self._set_page_index(
            next_page_index(self._page_index, self._pagination_state())
        )

    def move_previous_page(self) -> bool:
        """Move to previous page if possible, returning whether index changed."""
        return self._set_page_index(
            previous_page_index(self._page_index, self._pagination_state())
        )

    def update_pagination_text(self, target_id: str) -> None:
        """Render shared pagination label into the target static widget."""
        update_static_text(self, target_id, pagination_label(self._pagination_state()))

    def update_screen_message(self, target_id: str, text: str) -> None:
        """Render one screen-level status/message line."""
        update_static_text(self, target_id, text)

    @staticmethod
    def _normalized_page_size(visible_rows: int) -> int:
        return max(1, visible_rows)

    def _table_for(self, table_id: str) -> DataTable:
        return self.query_one(self._table_selector(table_id), DataTable)

    @staticmethod
    def _table_selector(table_id: str) -> str:
        return f"#{table_id}"

    def _set_clamped_page_index(self, candidate_index: int) -> bool:
        return self._set_page_index(
            clamp_page_index(candidate_index, self._pagination_state())
        )

    def _set_page_index(self, next_index: int) -> bool:
        if next_index == self._page_index:
            return False
        self._page_index = next_index
        return True

    def _pagination_state(self) -> PaginationState:
        raise NotImplementedError
