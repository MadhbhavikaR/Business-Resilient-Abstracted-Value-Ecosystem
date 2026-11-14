"""Repeatable key, value, and type rows for the input-form popup."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, Select

KEY_VALUE_TYPE_TEXT = "text"
KEY_VALUE_TYPE_PASSWORD = "password"
KEY_VALUE_TYPES = (KEY_VALUE_TYPE_TEXT, KEY_VALUE_TYPE_PASSWORD)


class BraveTuiInputFormKeyValueRows(Vertical):
    """Collects any number of key, value, and type rows.

    A row with type ``password`` masks its value on screen.
    """

    def __init__(
        self,
        *,
        field_id: str,
        initial_rows: Iterable[dict[str, str]],
        labels: dict[str, str],
    ) -> None:
        super().__init__(id=field_id, classes="brave-tui-kv-rows")
        self._field_id = field_id
        self._initial_rows = [dict(row) for row in initial_rows]
        self._labels = dict(labels)
        self._row_seq = 0

    def compose(self) -> ComposeResult:
        for row in self._initial_rows:
            yield self._build_row(row.get("key", ""), row.get("value", ""), row.get("type", ""))
        yield Button(self._labels["add"], id=self._add_button_id(), classes="brave-tui-kv-add")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id or ""
        if button_id == self._add_button_id():
            self.mount(self._build_row("", "", KEY_VALUE_TYPE_TEXT), before=event.button)
            event.stop()
            return
        if button_id.startswith(f"{self._field_id}-remove-"):
            event.button.parent.remove()
            event.stop()

    def on_select_changed(self, event: Select.Changed) -> None:
        select_id = event.select.id or ""
        if not select_id.endswith("-type"):
            return
        row_id = select_id.removesuffix("-type")
        value_input = self.query_one(f"#{row_id}-value", Input)
        value_input.password = event.value == KEY_VALUE_TYPE_PASSWORD

    def collect(self) -> list[dict[str, str]]:
        """Return rows that have a key or a value, in display order."""
        rows: list[dict[str, str]] = []
        for row in self.query(".brave-tui-kv-row"):
            key = row.query_one(".brave-tui-kv-key", Input).value.strip()
            value = row.query_one(".brave-tui-kv-value", Input).value
            value_type = str(row.query_one(".brave-tui-kv-type", Select).value)
            if not key and not value:
                continue
            rows.append({"key": key, "value": value, "type": value_type})
        return rows

    def _add_button_id(self) -> str:
        return f"{self._field_id}-add"

    def _build_row(self, key: str, value: str, value_type: str) -> Horizontal:
        self._row_seq += 1
        row_id = f"{self._field_id}-row-{self._row_seq}"
        selected_type = value_type if value_type in KEY_VALUE_TYPES else KEY_VALUE_TYPE_TEXT
        return Horizontal(
            Input(
                value=key,
                placeholder=self._labels["key"],
                id=f"{row_id}-key",
                classes="brave-tui-kv-key",
            ),
            Select(
                [
                    (self._labels["type_text"], KEY_VALUE_TYPE_TEXT),
                    (self._labels["type_password"], KEY_VALUE_TYPE_PASSWORD),
                ],
                value=selected_type,
                allow_blank=False,
                id=f"{row_id}-type",
                classes="brave-tui-kv-type",
            ),
            Input(
                value=value,
                placeholder=self._labels["value"],
                password=selected_type == KEY_VALUE_TYPE_PASSWORD,
                id=f"{row_id}-value",
                classes="brave-tui-kv-value",
            ),
            Button(
                self._labels["remove"],
                id=f"{self._field_id}-remove-{self._row_seq}",
                classes="brave-tui-kv-remove",
            ),
            id=row_id,
            classes="brave-tui-kv-row",
        )

    @staticmethod
    def validate_rows(rows: Any) -> str:
        """Return an error message for invalid rows, or an empty string."""
        if not isinstance(rows, list):
            return "rows must be a list"
        seen: set[str] = set()
        for row in rows:
            key = str(row.get("key", ""))
            if not key:
                return "every row needs a key"
            if key in seen:
                return f"duplicate key '{key}'"
            seen.add(key)
        return ""
