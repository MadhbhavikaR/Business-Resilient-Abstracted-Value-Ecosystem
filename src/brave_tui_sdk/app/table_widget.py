"""Read-only table widget with stable row identities and sort/select events."""

from __future__ import annotations

import json

from textual.app import ComposeResult
from textual.events import Key
from textual.message import Message
from textual.widgets import DataTable, Static

from brave_tui_sdk.app.table_attribute_parser import TableColumn
from brave_tui_sdk.app.table_cell_value_parser import TableRow
from brave_tui_sdk.parser.ui_node import UINode


class TableWidget(Static):
    """Read-only table wrapper around Textual DataTable."""

    class RowSelected(Message):
        """Emitted when a row is selected."""

        def __init__(self, table_id: str | None, row_id: str) -> None:
            """Store the table and row identifiers of the selected row.

            Args:
                table_id: The ``id`` of the table widget, or ``None``.
                row_id: The stable identifier of the selected row.

            """
            super().__init__()
            self.table_id = table_id
            self.row_id = row_id

    class Sorted(Message):
        """Emitted when user requests sorting."""

        def __init__(self, table_id: str | None, column_key: str, reverse: bool) -> None:
            """Store the sort request for one column.

            Args:
                table_id: The ``id`` of the table widget, or ``None``.
                column_key: The key of the column to sort.
                reverse: ``True`` for descending order, ``False`` for ascending.

            """
            super().__init__()
            self.table_id = table_id
            self.column_key = column_key
            self.reverse = reverse

    def __init__(self, node: UINode) -> None:
        """Parse the table markup and create the underlying DataTable.

        Args:
            node: The parsed ``table`` markup node that defines the columns and rows.

        """
        super().__init__()
        self._node = node
        self._columns, self._rows = self._parse_table_contract(node)
        self._table = DataTable(id=f"{node.element_id}-table" if node.element_id else None)
        self._sort_reverse: dict[str, bool] = {}

    def compose(self) -> ComposeResult:
        """Yield the underlying DataTable."""
        yield self._table

    def on_mount(self) -> None:
        """Add the columns and rows to the DataTable after the widget mounts."""
        self._table.cursor_type = "row"
        self._table.zebra_stripes = True
        keys = [column.key for column in self._columns]
        for column in self._columns:
            self._table.add_column(column.label, key=column.key)
        for row in self._rows:
            values = [self._format_value(row.values.get(key, ""), self._column_for(key).fmt) for key in keys]
            self._table.add_row(*values, key=row.row_id)

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Post a ``RowSelected`` message for the row the user selected.

        Args:
            event: The DataTable row-selected event.

        """
        row_key = str(getattr(event.row_key, "value", event.row_key))
        self.post_message(self.RowSelected(self.id, row_key))

    def on_key(self, event: Key) -> None:
        """Sort the cursor column when the user presses ``s``.

        Each press toggles the sort direction of a sortable column and posts a
        ``Sorted`` message. Other keys and non-sortable columns are ignored.

        Args:
            event: The Textual key event.

        """
        if event.key.lower() != "s":
            return
        coordinate = self._table.cursor_coordinate
        column_index = int(getattr(coordinate, "column", 0))
        if column_index < 0 or column_index >= len(self._columns):
            return
        column = self._columns[column_index]
        if not column.sortable:
            return
        reverse = not self._sort_reverse.get(column.key, False)
        self._sort_reverse[column.key] = reverse
        self._table.sort(column_index, reverse=reverse)
        self.post_message(self.Sorted(self.id, column.key, reverse))
        event.stop()

    def _column_for(self, key: str) -> TableColumn:
        for column in self._columns:
            if column.key == key:
                return column
        return TableColumn(key=key, label=key)

    def _format_value(self, raw: str, fmt: str) -> str:
        value = raw
        if fmt == "int":
            try:
                value = str(int(raw))
            except ValueError:
                value = raw
        elif fmt == "float":
            try:
                value = f"{float(raw):.4g}"
            except ValueError:
                value = raw
        elif fmt == "bool":
            value = "true" if raw.strip().lower() in {"1", "true", "yes", "on"} else "false"
        elif fmt == "json":
            try:
                value = json.dumps(json.loads(raw), sort_keys=True)
            except (TypeError, ValueError):
                value = raw
        return value

    def _parse_table_contract(self, node: UINode) -> tuple[list[TableColumn], list[TableRow]]:
        columns: list[TableColumn] = []
        rows: list[TableRow] = []
        for child in node.children:
            if isinstance(child, UINode) and child.tag == "column":
                key = child.attrs.get("key", "").strip()
                label = child.attrs.get("label", key).strip() or key
                if not key:
                    raise ValueError("<column> requires key attribute.")
                columns.append(
                    TableColumn(
                        key=key,
                        label=label,
                        fmt=child.attrs.get("format", "text").strip().lower() or "text",
                        sortable=child.attrs.get("sortable", "").strip().lower()
                        in {"", "1", "true", "yes", "on"},
                    )
                )

        html_rows = self._collect_html_rows(node)
        if not columns and html_rows:
            columns = self._derive_html_columns(node, html_rows)

        if html_rows:
            rows.extend(self._parse_html_rows(html_rows, columns))
        else:
            rows.extend(self._parse_contract_rows(node, columns))
        if not columns:
            raise ValueError("<table> requires one or more <column> entries.")
        return columns, rows

    def _parse_contract_rows(self, node: UINode, columns: list[TableColumn]) -> list[TableRow]:
        rows: list[TableRow] = []
        for child in node.children:
            if not isinstance(child, UINode) or child.tag != "row":
                continue
            row_id = child.attrs.get("id", "").strip()
            if not row_id:
                raise ValueError("<row> requires id attribute for stable identity.")
            cells = [cell for cell in child.children if isinstance(cell, UINode) and cell.tag == "cell"]
            values: dict[str, str] = {}
            for index, cell in enumerate(cells):
                key = cell.attrs.get("column", "").strip()
                if not key:
                    if index >= len(columns):
                        raise ValueError("Cell without column requires matching declared columns.")
                    key = columns[index].key
                text_parts = [part for part in cell.children if isinstance(part, str)]
                values[key] = "".join(text_parts).strip()
            rows.append(TableRow(row_id=row_id, values=values))
        return rows

    def _collect_html_rows(self, node: UINode) -> list[UINode]:
        rows: list[UINode] = []
        for child in node.children:
            if not isinstance(child, UINode):
                continue
            if child.tag == "tr":
                rows.append(child)
            elif child.tag in {"thead", "tbody", "tfoot"}:
                for nested in child.children:
                    if isinstance(nested, UINode) and nested.tag == "tr":
                        rows.append(nested)
        return rows

    def _derive_html_columns(self, node: UINode, rows: list[UINode]) -> list[TableColumn]:
        columns: list[TableColumn] = []
        group = next(
            (child for child in node.children if isinstance(child, UINode) and child.tag == "colgroup"),
            None,
        )
        if group is not None:
            index = 0
            for child in group.children:
                if not isinstance(child, UINode) or child.tag != "col":
                    continue
                index += 1
                key = child.attrs.get("key", "").strip() or f"col{index}"
                label = child.attrs.get("label", "").strip() or key
                columns.append(
                    TableColumn(
                        key=key,
                        label=label,
                        fmt=child.attrs.get("format", "text").strip().lower() or "text",
                        sortable=child.attrs.get("sortable", "").strip().lower()
                        in {"", "1", "true", "yes", "on"},
                    )
                )
            if columns:
                return columns

        header_row = next(
            (
                row
                for row in rows
                if any(isinstance(cell, UINode) and cell.tag == "th" for cell in row.children)
            ),
            rows[0],
        )
        index = 0
        for cell in header_row.children:
            if not isinstance(cell, UINode) or cell.tag not in {"th", "td"}:
                continue
            index += 1
            label = "".join(part for part in cell.children if isinstance(part, str)).strip()
            key = cell.attrs.get("key", "").strip() or f"col{index}"
            columns.append(TableColumn(key=key, label=label or key))
        return columns

    def _parse_html_rows(self, rows: list[UINode], columns: list[TableColumn]) -> list[TableRow]:
        parsed: list[TableRow] = []
        for row_index, row in enumerate(rows, start=1):
            row_id = row.attrs.get("id", "").strip() or f"row-{row_index}"
            values: dict[str, str] = {}
            column_index = 0
            has_data_cell = False
            for cell in row.children:
                if not isinstance(cell, UINode) or cell.tag not in {"th", "td"}:
                    continue
                if cell.tag == "td":
                    has_data_cell = True
                if column_index >= len(columns):
                    break
                key = columns[column_index].key
                values[key] = "".join(part for part in cell.children if isinstance(part, str)).strip()
                column_index += 1
            if values and has_data_cell:
                parsed.append(TableRow(row_id=row_id, values=values))
        return parsed
