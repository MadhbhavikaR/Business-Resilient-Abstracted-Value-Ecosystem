"""Editable grid subsystem built on top of Textual DataTable."""

from __future__ import annotations

import json

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key
from textual.message import Message
from textual.widgets import DataTable, Input, Static

from brave_tui_sdk.app.editable_grid_row_parser import EditContext
from brave_tui_sdk.app.table_attribute_parser import TableColumn
from brave_tui_sdk.app.table_cell_value_parser import TableRow
from brave_tui_sdk.parser.ui_node import UINode


class EditableGridWidget(Vertical):
    """Editable table with commit/cancel, typed validation and dirty tracking."""

    class CellCommitted(Message):
        """Emitted when one edited cell is committed."""

        def __init__(
            self,
            grid_id: str | None,
            row_id: str,
            column_key: str,
            value: str,
            dirty: bool,
        ) -> None:
            """Store the details of a committed cell edit.

            Args:
                grid_id: The ``id`` of the grid widget, or ``None``.
                row_id: The stable identifier of the edited row.
                column_key: The key of the edited column.
                value: The committed cell value.
                dirty: Whether the cell now differs from its initial value.

            """
            super().__init__()
            self.grid_id = grid_id
            self.row_id = row_id
            self.column_key = column_key
            self.value = value
            self.dirty = dirty

    class CellEditCancelled(Message):
        """Emitted when an active edit is cancelled."""

        def __init__(self, grid_id: str | None, row_id: str, column_key: str) -> None:
            """Store the identifiers of the cell whose edit was cancelled.

            Args:
                grid_id: The ``id`` of the grid widget, or ``None``.
                row_id: The stable identifier of the row being edited.
                column_key: The key of the column being edited.

            """
            super().__init__()
            self.grid_id = grid_id
            self.row_id = row_id
            self.column_key = column_key

    def __init__(self, node: UINode) -> None:
        """Parse the grid markup and create the table, editor, and status widgets.

        Args:
            node: The parsed grid markup node that defines the columns and rows.

        """
        super().__init__()
        self._node = node
        self._columns, self._rows = self._parse_contract(node)
        self._table = DataTable(id=f"{node.element_id}-table" if node.element_id else None)
        self._editor = Input(
            placeholder="Edit value and press Enter",
            id=f"{node.element_id}-editor",
        )
        self._status = Static("", id=f"{node.element_id}-status")
        self._editor.display = False
        self._edit_context: EditContext | None = None
        self._initial_values = {
            (row.row_id, key): row.values.get(key, "")
            for row in self._rows
            for key in [column.key for column in self._columns]
        }
        self._dirty_cells: set[tuple[str, str]] = set()

    def compose(self) -> ComposeResult:
        """Yield the table, the cell editor, and the status line."""
        yield self._table
        yield self._editor
        yield self._status

    def on_mount(self) -> None:
        """Add the columns and rows to the DataTable after the widget mounts."""
        self._table.cursor_type = "cell"
        self._table.zebra_stripes = True
        for column in self._columns:
            self._table.add_column(column.label, key=column.key)
        for row in self._rows:
            values = [row.values.get(column.key, "") for column in self._columns]
            self._table.add_row(*values, key=row.row_id)

    def on_key(self, event: Key) -> None:
        """Start an edit on Enter in the table, or cancel an edit on Escape.

        Args:
            event: The Textual key event. Handled keys stop propagation.

        """
        key = event.key.lower()
        focused = self.app.focused if self.app is not None else None
        if key in {"enter", "return"} and focused is self._table:
            self._begin_edit()
            event.stop()
            return
        if key == "escape" and focused is self._editor and self._edit_context is not None:
            self._cancel_edit()
            event.stop()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Commit the edit when the user submits the cell editor.

        Args:
            event: The submitted event from the editor input. Events from other
                inputs, or submissions with no active edit, are ignored.

        """
        if event.input is not self._editor or self._edit_context is None:
            return
        self._commit_edit(event.value)

    def _begin_edit(self) -> None:
        coordinate = self._table.cursor_coordinate
        row_index = int(getattr(coordinate, "row", -1))
        column_index = int(getattr(coordinate, "column", -1))
        if row_index < 0 or column_index < 0:
            return
        row_key = self._table.coordinate_to_cell_key(coordinate).row_key
        row_id = str(getattr(row_key, "value", row_key))
        column_key = self._columns[column_index].key
        current_value = str(self._table.get_cell_at(coordinate))
        self._edit_context = EditContext(
            row_id=row_id,
            column_key=column_key,
            original_value=current_value,
        )
        self._editor.value = current_value
        self._editor.display = True
        self._editor.focus()
        self._status.update(f"editing {row_id}.{column_key}")

    def _commit_edit(self, raw_value: str) -> None:
        ctx = self._edit_context
        if ctx is None:
            return
        fmt = self._format_for(ctx.column_key)
        valid, normalized, error = self._validate(raw_value, fmt)
        if not valid:
            self._status.update(error)
            return
        self._table.update_cell(ctx.row_id, ctx.column_key, normalized)
        initial = self._initial_values.get((ctx.row_id, ctx.column_key), "")
        if normalized != initial:
            self._dirty_cells.add((ctx.row_id, ctx.column_key))
        else:
            self._dirty_cells.discard((ctx.row_id, ctx.column_key))
        self._editor.display = False
        self._edit_context = None
        self._table.focus()
        self._status.update(f"saved {ctx.row_id}.{ctx.column_key}")
        self.post_message(
            self.CellCommitted(
                grid_id=self.id,
                row_id=ctx.row_id,
                column_key=ctx.column_key,
                value=normalized,
                dirty=(ctx.row_id, ctx.column_key) in self._dirty_cells,
            )
        )

    def _cancel_edit(self) -> None:
        ctx = self._edit_context
        if ctx is None:
            return
        self._editor.display = False
        self._edit_context = None
        self._table.focus()
        self._status.update(f"cancelled {ctx.row_id}.{ctx.column_key}")
        self.post_message(self.CellEditCancelled(self.id, ctx.row_id, ctx.column_key))

    def _format_for(self, key: str) -> str:
        for column in self._columns:
            if column.key == key:
                return column.fmt
        return "text"

    def _validate(self, raw: str, fmt: str) -> tuple[bool, str, str]:
        candidate = raw.strip()
        validators = {
            "int": self._validate_int,
            "float": self._validate_float,
            "bool": self._validate_bool,
            "json": self._validate_json,
        }
        validator = validators.get(fmt)
        if validator is None:
            return True, raw, ""
        return validator(candidate, raw)

    @staticmethod
    def _validate_int(candidate: str, raw: str) -> tuple[bool, str, str]:
        try:
            return True, str(int(candidate)), ""
        except ValueError:
            return False, raw, "expected integer value"

    @staticmethod
    def _validate_float(candidate: str, raw: str) -> tuple[bool, str, str]:
        try:
            return True, str(float(candidate)), ""
        except ValueError:
            return False, raw, "expected float value"

    @staticmethod
    def _validate_bool(candidate: str, raw: str) -> tuple[bool, str, str]:
        lowered = candidate.lower()
        if lowered in {"1", "true", "yes", "on"}:
            return True, "true", ""
        if lowered in {"0", "false", "no", "off"}:
            return True, "false", ""
        return False, raw, "expected boolean value"

    @staticmethod
    def _validate_json(candidate: str, raw: str) -> tuple[bool, str, str]:
        try:
            parsed = json.loads(candidate)
            return True, json.dumps(parsed, sort_keys=True), ""
        except (TypeError, ValueError):
            return False, raw, "expected valid JSON value"

    def _parse_contract(self, node: UINode) -> tuple[list[TableColumn], list[TableRow]]:
        columns: list[TableColumn] = []
        rows: list[TableRow] = []
        for child in node.children:
            if not isinstance(child, UINode):
                continue
            if child.tag == "column":
                columns.append(self._parse_column_contract(child))
            elif child.tag == "row":
                rows.append(self._parse_row_contract(child, columns))
        if not columns:
            raise ValueError("<data-grid> requires one or more <column> entries.")
        return columns, rows

    def _parse_column_contract(self, node: UINode) -> TableColumn:
        key = node.attrs.get("key", "").strip()
        if not key:
            raise ValueError("<column> requires key attribute.")
        return TableColumn(
            key=key,
            label=node.attrs.get("label", key).strip() or key,
            fmt=node.attrs.get("format", "text").strip().lower() or "text",
            sortable=False,
        )

    def _parse_row_contract(self, node: UINode, columns: list[TableColumn]) -> TableRow:
        row_id = node.attrs.get("id", "").strip()
        if not row_id:
            raise ValueError("<row> requires id attribute for stable identity.")
        cells = [item for item in node.children if isinstance(item, UINode) and item.tag == "cell"]
        values: dict[str, str] = {}
        for index, cell in enumerate(cells):
            key = self._resolve_cell_column_key(cell, index, columns)
            text_parts = [part for part in cell.children if isinstance(part, str)]
            values[key] = "".join(text_parts).strip()
        return TableRow(row_id=row_id, values=values)

    @staticmethod
    def _resolve_cell_column_key(cell: UINode, index: int, columns: list[TableColumn]) -> str:
        key = cell.attrs.get("column", "").strip()
        if key:
            return key
        if index >= len(columns):
            raise ValueError("Cell without column requires matching declared columns.")
        return columns[index].key
