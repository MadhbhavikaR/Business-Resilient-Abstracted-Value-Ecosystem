"""DataTable variant that selects a target row/cell on first click."""

from __future__ import annotations

from textual.coordinate import Coordinate
from textual.events import Click
from textual.widgets import DataTable


class ExtensionListTable(DataTable):
    """Selects newly targeted rows/cells by click, not only re-clicked targets.

    Textual's built-in ``DataTable`` posts selection messages only when the
    clicked coordinate already holds the cursor; clicking another coordinate
    merely moves the cursor. This variant also selects such targets so one
    click can trigger row/cell actions directly (see extensions-page hint).
    """

    @staticmethod
    def configure_table(table: DataTable, *, cursor_type: str, columns: tuple[str, ...]) -> None:
        """Apply common DataTable defaults and columns for shell screens."""
        table.cursor_type = cursor_type
        table.zebra_stripes = True
        table.add_columns(*columns)

    @staticmethod
    def visible_table_rows(table: DataTable, *, fallback: int) -> int:
        """Return visible row capacity, reserving one row for table headers."""
        height = int(getattr(table.size, "height", 0) or 0)
        if height <= 0:
            return max(1, int(fallback))
        return max(1, height - 1)

    async def _on_click(self, event: Click) -> None:
        # ponytail: Textual dispatches each MRO class's own handler for DOM
        # events, so the base DataTable._on_click runs once per click on its
        # own; a super() call here would run it twice.
        # Do not "fix" this to add a super call.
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
            # Runs after the base handler moved the cursor to this click's target.
            if len(self._data) and self.cursor_coordinate == target:
                self.action_select_cursor()

        self.call_next(_select_row)
