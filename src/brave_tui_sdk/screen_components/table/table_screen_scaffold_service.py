"""Shared table-screen scaffold for paginated modal views."""

from __future__ import annotations

from textual.widgets import DataTable
from brave_tui_sdk.screen_components.form_field.form_field_feedback_service import (
    update_static_text,
)
from brave_tui_sdk.screen_components.table.extension_list_table import ExtensionListTable
from brave_tui_sdk.screen_components.table.pagination_state_like import PaginationStateLike
from brave_tui_sdk.screen_components.table.table_navigation_service import PaginationNavigation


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
        """Configure a table by id and return it.

        Args:
            table_id: DOM id of the DataTable, without the leading ``#``.
            cursor_type: Textual cursor type, such as ``"row"`` or ``"cell"``.
            columns: Column labels to add to the table.

        Returns:
            The configured DataTable.

        """
        table = self._table_for(table_id)
        ExtensionListTable.configure_table(table, cursor_type=cursor_type, columns=columns)
        return table

    def sync_page_size_to_table(self, table_id: str) -> bool:
        """Set the page size from the table's visible row count.

        Does nothing when automatic page sizing is off. When the page size
        changes, the page index is clamped to the new range.

        Args:
            table_id: DOM id of the DataTable, without the leading ``#``.

        Returns:
            ``True`` if the page size or page index changed, otherwise ``False``.

        """
        if not self._auto_page_size:
            return False

        table = self._table_for(table_id)
        visible_rows = ExtensionListTable.visible_table_rows(table, fallback=self._page_size)
        next_page_size = self._normalized_page_size(visible_rows)
        if next_page_size == self._page_size:
            return False

        self._page_size = next_page_size
        self._set_clamped_page_index(self._page_index)
        return True

    def move_next_page(self) -> bool:
        """Move to the next page when navigation is enabled.

        Returns:
            ``True`` if the page index changed, otherwise ``False``.

        """
        return self._set_page_index(
            PaginationNavigation.next_page_index(self._page_index, self._pagination_state())
        )

    def move_previous_page(self) -> bool:
        """Move to the previous page when navigation is enabled.

        Returns:
            ``True`` if the page index changed, otherwise ``False``.

        """
        return self._set_page_index(
            PaginationNavigation.previous_page_index(self._page_index, self._pagination_state())
        )

    def update_pagination_text(self, target_id: str) -> None:
        """Write the current pagination label into a ``Static`` widget.

        Args:
            target_id: DOM id of the ``Static`` widget, without the leading ``#``.

        """
        update_static_text(self, target_id, PaginationNavigation.pagination_label(self._pagination_state()))

    def update_screen_message(self, target_id: str, text: str) -> None:
        """Write a message into a ``Static`` widget.

        Args:
            target_id: DOM id of the ``Static`` widget, without the leading ``#``.
            text: Message text to display.

        """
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
            PaginationNavigation.clamp_page_index(candidate_index, self._pagination_state())
        )

    def _set_page_index(self, next_index: int) -> bool:
        if next_index == self._page_index:
            return False
        self._page_index = next_index
        return True

    def _pagination_state(self) -> PaginationStateLike:
        raise NotImplementedError
