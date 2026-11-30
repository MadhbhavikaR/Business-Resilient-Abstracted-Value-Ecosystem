"""Interactive extension settings editor with pagination, search, and typed validation."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key, Resize
from textual.message import Message
from textual.widgets import DataTable, Input, Static
from brave_tui_sdk.bsml_screen_contract import BsmlScreenContract
from brave_tui_sdk.screen_components.breadcrump.breadcrump_model import BreadcrumbSegmentSelected
from brave_tui_sdk.screen_components.breadcrump.breadcrump_screen import Breadcrumb
from brave_tui_sdk.screen_components.table.table_screen_scaffold_service import TableScreenScaffold
from brave_tui_sdk.workspace_activity_panel import WorkspaceActivityPanel
from brave_tui.tui_models.brave_tui_pagination_state import PaginationState

_SCREEN_CONTRACT = BsmlScreenContract.from_screen_file(
    __file__,
    fallback_bsml_files=(Path(__file__).resolve().parents[1] / "brave_tui_activity_screens.bsml",),
)
_SCREEN_CONFIG_ID = "settings-screen-content"


def required_screen_text(element_id: str) -> str:
    return _SCREEN_CONTRACT.screen_text_required(element_id)


def required_screen_format(element_id: str, **values: str | int) -> str:
    return _SCREEN_CONTRACT.screen_format_required(element_id, **values)


def screen_attr(attr_name: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_attr(_SCREEN_CONFIG_ID, attr_name, default)


class ExtensionSettingsScreen(TableScreenScaffold, WorkspaceActivityPanel):
    """Editable extension settings page with row-level reset, search, and pagination."""

    DEFAULT_CSS = _SCREEN_CONTRACT.required_css_text()

    class SettingUpdated(Message):
        """Raised when one setting override is updated."""

        def __init__(self, extension_name: str, key: str, value: object) -> None:
            super().__init__()
            self.extension_name = extension_name
            self.key = key
            self.value = value

    class SettingReset(Message):
        """Raised when one setting override is reset to defaults."""

        def __init__(self, extension_name: str, key: str) -> None:
            super().__init__()
            self.extension_name = extension_name
            self.key = key

    class SessionClosed(Message):
        """Raised when the settings screen closes and reports dirty state."""

        def __init__(self, extension_name: str, dirty: bool) -> None:
            super().__init__()
            self.extension_name = extension_name
            self.dirty = bool(dirty)

    class BackRequested(Message):
        """Raised when the user goes back from the settings page to the extensions list."""

    def __init__(
        self,
        extension_name: str,
        version: str,
        entry_point: str,
        defaults: dict[str, object],
        overrides: dict[str, object],
        descriptions: dict[str, str] | None = None,
        page_size: int | None = None,
        *,
        config_overrides: dict[str, str] | None = None,
    ) -> None:
        super().__init__(id="extension-settings-page")
        self._extension_name = extension_name
        self._version = version
        self._entry_point = entry_point
        self._defaults = dict(defaults)
        self._overrides = dict(overrides)
        self._descriptions = {
            str(key): str(value) for key, value in (descriptions or {}).items() if str(key).strip()
        }
        self._auto_page_size = page_size is None
        self._page_size = max(1, int(page_size)) if page_size is not None else 1
        self._all_keys = [
            key
            for key in sorted(set(self._defaults) | set(self._overrides), key=str.lower)
            if key.strip() != "..."
        ]
        self._search_query = ""
        self._page_index = 0
        self._selected_key = self._all_keys[0] if self._all_keys else ""
        self._table_mode = "row"
        self._selected_column = 0
        self._session_dirty = False
        self._config_overrides = dict(config_overrides or {})
        self._table_cursor_type = self._config_value("data-cursor-type", "row")
        self._dismiss_key = self._key_setting("data-key-dismiss", "b", "settings-key-dismiss")
        self._group_key = self._key_setting("data-key-group-focus", "g", "settings-key-group-focus")
        self._next_page_key = self._key_setting("data-key-next-page", "n", "settings-key-next-page")
        self._prev_page_key = self._key_setting("data-key-prev-page", "p", "settings-key-prev-page")
        self._save_key = self._key_setting("data-key-save", "s", "settings-key-save")
        self._reset_key = self._key_setting("data-key-reset", "d", "settings-key-reset")
        self._search_key = self._key_setting("data-key-search", "/", "settings-key-search")
        self._escape_key = self._key_setting("data-key-escape", "escape", "settings-key-escape")
        self._left_key = self._key_setting("data-key-left", "left", "settings-key-left")
        self._right_key = self._key_setting("data-key-right", "right", "settings-key-right")
        self._enter_keys = self._csv_setting("data-key-enter", "enter,return")
        self._cell_mode_key = self._key_setting(
            "data-key-cell-mode",
            "f2",
            "settings-key-cell-mode",
        )
        self._override_column = self._int_setting(
            "data-column-override-index",
            "4",
            "settings-column-override-index",
        )
        self._reset_column = self._int_setting(
            "data-column-reset-index",
            "5",
            "settings-column-reset-index",
        )

    def compose(self) -> ComposeResult:
        with Vertical(id="extension-settings-page-viewport"):
            with Vertical(id="extension-settings-page-panel"):
                yield Breadcrumb(
                    required_screen_text("settings-breadcrumb-primary"),
                    required_screen_text("settings-breadcrumb-secondary"),
                    widget_id="settings-page-breadcrumb",
                )
                yield Static(
                    f"{self._extension_name} v{self._version} ({self._entry_point})",
                    id="settings-page-title",
                )
                yield Static(
                    required_screen_text("settings-hint"),
                    id="settings-page-hint",
                )
                yield Input(
                    placeholder=required_screen_text("settings-search-placeholder"),
                    id="settings-page-search",
                )
                yield DataTable(id="settings-page-table")
                yield Static("", id="settings-page-pagination")
                yield Input(
                    placeholder=required_screen_text("settings-input-placeholder"),
                    id="settings-page-input",
                )
                yield Static("", id="settings-page-message")

    def on_mount(self) -> None:
        self.configure_screen_table(
            "settings-page-table",
            cursor_type=self._table_cursor_type,
            columns=(
                required_screen_text("settings-column-key"),
                required_screen_text("settings-column-type"),
                required_screen_text("settings-column-description"),
                required_screen_text("settings-column-default"),
                required_screen_text("settings-column-override"),
                required_screen_text("settings-column-reset"),
            ),
        )
        self.call_next(self._render_after_layout)
        self._focus_table()

    def _render_after_layout(self) -> None:
        self._sync_page_size_to_table()
        self._render_page()

    def on_resize(self, _event: Resize) -> None:
        if self._sync_page_size_to_table():
            self._render_page()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "settings-page-search":
            return
        self._search_query = event.value.strip().lower()
        self._page_index = 0
        self._render_page()

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        input_focused = self._is_input_focused()
        handled = self._handle_input_focused_key(key) if input_focused else self._handle_table_key(key)
        if handled:
            event.stop()

    def _handle_input_focused_key(self, key: str) -> bool:
        if key in self._enter_keys:
            self._save_selected(sync_from_table=False)
            self._focus_table()
            return True
        if key == self._escape_key:
            self._focus_table()
            self._show_message(required_screen_text("settings-message-edit-cancelled"))
            return True
        return False

    def _handle_table_key(self, key: str) -> bool:
        if key == self._escape_key:
            self._handle_escape_table_mode()
            return True

        simple_actions = {
            self._dismiss_key: self._go_back,
            self._group_key: self._cycle_group_focus,
            self._next_page_key: self._next_page,
            self._prev_page_key: self._previous_page,
            self._save_key: lambda: self._save_selected(sync_from_table=True),
            self._reset_key: lambda: self._reset_selected(sync_from_table=True),
            self._cell_mode_key: self.action_start_cell_mode,
        }
        if key == self._search_key:
            self.query_one("#settings-page-search", Input).focus()
            return True
        action = simple_actions.get(key)
        if action is not None:
            action()
            return True

        if key in {self._left_key, self._right_key} and self._table_mode == "cell":
            self._move_selected_column(1 if key == self._right_key else -1)
            return True
        if key in self._enter_keys:
            self._handle_enter_table_mode()
            return True
        return False

    def _handle_escape_table_mode(self) -> None:
        if self._table_mode == "cell":
            self._set_row_mode()
            return
        self._close_screen()

    def _handle_enter_table_mode(self) -> None:
        self._sync_selected_from_table()
        if self._table_mode == "row":
            self._enter_cell_mode_for_selected_row()
            return
        self._activate_selected_cell()

    def action_start_cell_mode(self) -> None:
        if self._table_mode == "row":
            self._sync_selected_from_table()
            self._enter_cell_mode_for_selected_row()
            return
        self._activate_selected_cell()

    def on_data_table_row_selected(self, _event: DataTable.RowSelected) -> None:
        row_value = getattr(_event, "cursor_row", None)
        if row_value is None:
            row_value = getattr(getattr(_event, "coordinate", None), "row", -1)
        row = int(getattr(row_value, "value", row_value))
        self._sync_selected_from_table(row=row)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        row_value = getattr(event, "cursor_row", None)
        if row_value is None:
            row_value = getattr(getattr(event, "coordinate", None), "row", -1)
        row = int(getattr(row_value, "value", row_value))
        self._sync_selected_from_table(row=row)

    def on_data_table_cell_highlighted(self, event: DataTable.CellHighlighted) -> None:
        row = int(getattr(getattr(event, "coordinate", None), "row", -1))
        column = int(getattr(getattr(event, "coordinate", None), "column", self._selected_column))
        self._selected_column = column
        self._sync_selected_from_table(row=row)

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        row = int(getattr(event.coordinate, "row", -1))
        self._selected_column = int(getattr(event.coordinate, "column", 0))
        self._sync_selected_from_table(row=row)
        self._set_cell_mode()
        if self._is_selected_column_editable():
            self._start_edit_selected()
            return
        if self._selected_column == self._reset_column:
            self._reset_selected()

    def _sync_page_size_to_table(self) -> bool:
        return self.sync_page_size_to_table("settings-page-table")

    def _render_page(self) -> None:
        table = self.query_one("#settings-page-table", DataTable)
        table.clear(columns=False)

        page_keys = self._page_keys()
        if not page_keys:
            empty_text = "(no matching keys)" if self._search_query else "(none)"
            table.add_row(empty_text, "-", "-", "-", "-", "-")
            self._selected_key = ""
            self.query_one("#settings-page-input", Input).value = ""
            self.update_pagination_text("settings-page-pagination")
            return

        for key in page_keys:
            default_value = self._defaults.get(key)
            override_value = self._overrides.get(key)
            table.add_row(
                key,
                self._value_type_name(default_value, override_value),
                self._render_description(self._descriptions.get(key, "")),
                self._render_value(default_value),
                self._render_value(override_value),
                "reset",
                key=key,
            )

        if self._selected_key not in page_keys:
            self._selected_key = page_keys[0]
        self._apply_input_from_selected()

        self.update_pagination_text("settings-page-pagination")

    def _page_keys(self) -> list[str]:
        keys = self._filtered_keys()
        if not keys:
            return []
        start = self._page_index * self._page_size
        end = start + self._page_size
        return keys[start:end]

    def _filtered_keys(self) -> list[str]:
        if not self._search_query:
            return list(self._all_keys)
        query = self._search_query
        return [key for key in self._all_keys if query in key.lower()]

    def _next_page(self) -> None:
        if not self.move_next_page():
            return
        self._render_page()

    def _previous_page(self) -> None:
        if not self.move_previous_page():
            return
        self._render_page()

    def action_next_page(self) -> None:
        self._next_page()

    def action_previous_page(self) -> None:
        self._previous_page()

    def _sync_selected_from_table(self, row: int | None = None) -> None:
        if row is None:
            table = self.query_one("#settings-page-table", DataTable)
            coordinate = table.cursor_coordinate
            row_index = int(getattr(coordinate, "row", -1))
        else:
            row_index = int(row)
        page_keys = self._page_keys()
        if row_index < 0 or row_index >= len(page_keys):
            return
        self._selected_key = page_keys[row_index]
        self._apply_input_from_selected()

    def _set_row_mode(self) -> None:
        self._table_mode = "row"
        table = self.query_one("#settings-page-table", DataTable)
        table.cursor_type = "row"
        self._selected_column = 0
        self._show_message(required_screen_text("settings-message-row-mode"))

    def _set_cell_mode(self) -> None:
        table = self.query_one("#settings-page-table", DataTable)
        self._table_mode = "cell"
        table.cursor_type = "cell"
        row = max(0, int(getattr(table.cursor_coordinate, "row", 0)))
        max_column = self._table_max_column_index(table)
        self._selected_column = max(0, min(self._selected_column, max_column))
        table.move_cursor(row=row, column=self._selected_column)
        self._show_message(required_screen_text("settings-message-cell-mode"))

    def _enter_cell_mode_for_selected_row(self) -> None:
        editable_columns = self._editable_columns_for_selected_row()
        if not editable_columns:
            self._show_message(required_screen_text("settings-message-no-editable-fields"))
            return
        self._selected_column = editable_columns[0]
        self._set_cell_mode()

    def _move_selected_column(self, delta: int) -> None:
        table = self.query_one("#settings-page-table", DataTable)
        row = max(0, int(getattr(table.cursor_coordinate, "row", 0)))
        editable_columns = self._editable_columns_for_selected_row()
        if not editable_columns:
            self._show_message(required_screen_text("settings-message-no-editable-fields"))
            return

        current = self._selected_column
        if current in editable_columns:
            index = editable_columns.index(current)
            next_index = max(0, min(index + delta, len(editable_columns) - 1))
            next_column = editable_columns[next_index]
        elif delta > 0:
            next_column = next(
                (col for col in editable_columns if col > current),
                editable_columns[0],
            )
        else:
            next_column = next(
                (col for col in reversed(editable_columns) if col < current),
                editable_columns[-1],
            )

        if next_column == current:
            return
        self._selected_column = next_column
        table.move_cursor(row=row, column=self._selected_column)

    def _activate_selected_cell(self) -> None:
        table = self.query_one("#settings-page-table", DataTable)
        self._selected_column = int(getattr(table.cursor_coordinate, "column", self._selected_column))
        if self._is_selected_column_editable():
            self._start_edit_selected()
            return
        if self._selected_column == self._reset_column:
            self._reset_selected()
            return
        self._show_message(required_screen_text("settings-message-read-only-cell"))

    def _editable_columns_for_selected_row(self) -> list[int]:
        if not self._selected_key:
            return []
        return [self._override_column]

    def _is_selected_column_editable(self) -> bool:
        return self._selected_column in self._editable_columns_for_selected_row()

    def _table_max_column_index(self, table: DataTable) -> int:
        columns = list(getattr(table, "columns", []))
        return max(0, len(columns) - 1)

    def _start_edit_selected(self, sync_from_table: bool = True) -> None:
        if sync_from_table:
            self._sync_selected_from_table()
        if not self._selected_key:
            return
        field = self.query_one("#settings-page-input", Input)
        self._apply_input_from_selected()
        field.focus()
        field.cursor_position = len(field.value)
        self._show_message(
            required_screen_format(
                "settings-message-editing-override",
                key=self._selected_key,
            )
        )

    def _apply_input_from_selected(self) -> None:
        field = self.query_one("#settings-page-input", Input)
        if not self._selected_key:
            field.value = ""
            return
        if self._selected_key in self._overrides:
            field.value = self._render_editable(self._overrides[self._selected_key])
        else:
            field.value = ""

    def _save_selected(self, sync_from_table: bool = True) -> None:
        if sync_from_table:
            self._sync_selected_from_table()
        if not self._selected_key:
            return
        field = self.query_one("#settings-page-input", Input)
        raw_text = field.value.strip()
        if not raw_text:
            self._reset_selected()
            return

        try:
            parsed = yaml.safe_load(raw_text)
            self._validate_type(self._selected_key, parsed)
        except (ValueError, TypeError, yaml.YAMLError) as exc:
            self._show_message(
                required_screen_format(
                    "settings-message-validation-failed",
                    error=str(exc),
                )
            )
            return

        if self._selected_key in self._overrides and self._overrides[self._selected_key] == parsed:
            self._show_message(
                required_screen_format(
                    "settings-message-override-unchanged",
                    key=self._selected_key,
                )
            )
            return

        self._overrides[self._selected_key] = parsed
        self._session_dirty = True
        self.post_message(self.SettingUpdated(self._extension_name, self._selected_key, parsed))
        self._render_page()
        self._show_message(
            required_screen_format(
                "settings-message-override-saved",
                key=self._selected_key,
            )
        )

    def _reset_selected(self, sync_from_table: bool = True) -> None:
        if sync_from_table:
            self._sync_selected_from_table()
        if not self._selected_key:
            return
        if self._selected_key not in self._overrides:
            self._show_message(
                required_screen_format(
                    "settings-message-default-active",
                    key=self._selected_key,
                )
            )
            return
        self._overrides.pop(self._selected_key, None)
        self._session_dirty = True
        self.post_message(self.SettingReset(self._extension_name, self._selected_key))
        self._render_page()
        self._show_message(
            required_screen_format(
                "settings-message-override-reset",
                key=self._selected_key,
            )
        )

    def _close_screen(self) -> None:
        self.post_message(self.SessionClosed(self._extension_name, self._session_dirty))
        self.close_panel()

    def _go_back(self) -> None:
        self.post_message(self.SessionClosed(self._extension_name, self._session_dirty))
        self.close_panel()
        self.post_message(self.BackRequested())

    def on_breadcrumb_segment_selected(self, event: BreadcrumbSegmentSelected) -> None:
        if event.breadcrumb_id != "settings-page-breadcrumb":
            return
        event.stop()
        if event.index == 0:
            self._go_back()

    def _cycle_group_focus(self) -> None:
        filtered = self._filtered_keys()
        if not filtered:
            return

        groups: list[str] = []
        for key in filtered:
            group = self._group_for_key(key)
            if group not in groups:
                groups.append(group)

        current_group = self._group_for_key(self._selected_key)
        if current_group in groups:
            index = groups.index(current_group)
            next_group = groups[(index + 1) % len(groups)]
        else:
            next_group = groups[0]

        next_key = next(
            (key for key in filtered if self._group_for_key(key) == next_group),
            filtered[0],
        )

        self._selected_key = next_key
        self._page_index = filtered.index(next_key) // self._page_size
        self._render_page()
        self._show_message(
            required_screen_format(
                "settings-message-group-focus",
                group=next_group,
            )
        )

    def _group_for_key(self, key: str) -> str:
        normalized = str(key or "").strip()
        if not normalized:
            return required_screen_text("settings-group-root")
        if "." in normalized:
            return normalized.split(".", 1)[0]
        return required_screen_text("settings-group-root")

    def _validate_type(self, key: str, parsed: object) -> None:
        if key not in self._defaults:
            return
        default_value = self._defaults[key]
        if default_value is None:
            return
        if not isinstance(parsed, type(default_value)):
            expected = type(default_value).__name__
            got = type(parsed).__name__
            raise TypeError(f"expected {expected}, got {got}")

    def _show_message(self, message: str) -> None:
        self.update_screen_message("settings-page-message", message)

    def _value_type_name(self, default_value: object, override_value: object) -> str:
        source = override_value if override_value is not None else default_value
        if source is None:
            return required_screen_text("settings-type-unknown")
        return type(source).__name__

    def _render_value(self, value: object) -> str:
        if value is None:
            return "-"
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=True, sort_keys=True)

    def _render_editable(self, value: object) -> str:
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=True)

    def _render_description(self, description: str) -> str:
        text = str(description or "").strip()
        return text or required_screen_text("settings-missing-description")

    def _focus_table(self) -> None:
        table = self.query_one("#settings-page-table", DataTable)
        table.focus()

    def _is_input_focused(self) -> bool:
        focused = self.app.focused
        return isinstance(focused, Input) and focused.id == "settings-page-input"

    def _pagination_state(self) -> PaginationState:
        return PaginationState(
            total_items=len(self._filtered_keys()),
            page_size=self._page_size,
            page_index=self._page_index,
        )

    def _key_setting(self, attr_name: str, default: str, element_id: str) -> str:
        value = self._config_value(attr_name, default).strip().lower()
        if not value:
            raise ValueError(f"Empty required key setting: {element_id}")
        return value

    def _int_setting(self, attr_name: str, default: str, element_id: str) -> int:
        raw = self._config_value(attr_name, default).strip()
        try:
            return int(raw)
        except ValueError as exc:
            raise ValueError(f"Invalid integer setting for: {element_id}") from exc

    def _csv_setting(self, attr_name: str, default: str) -> set[str]:
        values = [item.strip().lower() for item in self._config_value(attr_name, default).split(",")]
        return {value for value in values if value}

    def _config_value(self, attr_name: str, default: str) -> str:
        override = self._config_overrides.get(attr_name, "").strip()
        if override:
            return override
        value = screen_attr(attr_name, default).strip()
        return value if value else default
