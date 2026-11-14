"""DataTable variant that selects a target row/cell on first click."""

from __future__ import annotations

from textual.coordinate import Coordinate
from textual.events import Click
from textual.widgets import DataTable


class ExtensionListTable(DataTable):
    """Selects newly targeted rows/cells by click, not only re-clicked targets."""

    @staticmethod
    def configure_table(table: DataTable, *, cursor_type: str, columns: tuple[str, ...]) -> None:
        """Apply cursor mode, zebra stripes, and columns to a table.

        Args:
            table: DataTable to configure.
            cursor_type: Textual cursor type, such as ``"row"`` or ``"cell"``.
            columns: Column labels to add to the table.

        """
        table.cursor_type = cursor_type
        table.zebra_stripes = True
        table.add_columns(*columns)

    @staticmethod
    def visible_table_rows(table: DataTable, *, fallback: int) -> int:
        """Return the number of data rows that fit in the table height.

        One line is reserved for the header row.

        Args:
            table: DataTable whose rendered size is measured.
            fallback: Row count to use when the table has no measured height.

        Returns:
            The visible row count, at least 1.

        """
        height = int(getattr(table.size, "height", 0) or 0)
        if height <= 0:
            return max(1, int(fallback))
        return max(1, height - 1)

    async def _on_click(self, event: Click) -> None:
        meta = getattr(event.style, "meta", None) or {}
        row_index = meta.get("row")
        column_index = meta.get("column")
        newly_targeted = (
            self.cursor_type in {"row", "cell"}
            and isinstance(row_index, int)
            and isinstance(column_index, int)
            and row_index >= 0
            and column_index >= 0
            and Coordinate(row_index, column_index) != self.cursor_coordinate
        )
        if not newly_targeted:
            return

        target = Coordinate(row_index, column_index)

        def _select_row() -> None:
            if len(self._data) and self.cursor_coordinate == target:
                self.action_select_cursor()

        self.call_next(_select_row)
