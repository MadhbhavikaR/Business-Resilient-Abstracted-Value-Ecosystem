"""Interactive extension settings editor with pagination, search, and typed validation."""

from __future__ import annotations

import json

import yaml
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.events import Key, Resize
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import DataTable, Input, Static
from tui_breadcrumbs.breadcrumb import Breadcrumb
from tui_components.table_screen import TableScreenScaffold
from tui_models.pagination_state import PaginationState
from tui_shell.activity_screens_contract import screen_format, screen_text
from tui_shell.screen_asset_loader import load_screen_css


class ExtensionSettingsScreen(TableScreenScaffold, ModalScreen[None]):
    """Editable extension settings page with row-level reset, search, and pagination."""

    DEFAULT_CSS = load_screen_css("extension_settings_screen.tcss")

    BINDINGS = [
        Binding("n", "next_page", "Next Page", show=False, priority=True),
        Binding("p", "previous_page", "Previous Page", show=False, priority=True),
        Binding("f2", "start_cell_mode", "Cell Mode", show=False, priority=True),
    ]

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

    def __init__(
        self,
        extension_name: str,
        version: str,
        entry_point: str,
        defaults: dict[str, object],
        overrides: dict[str, object],
        descriptions: dict[str, str] | None = None,
        page_size: int | None = None,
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
        self._dismiss_key = self._key_setting("settings-key-dismiss", "b")
        self._group_key = self._key_setting("settings-key-group-focus", "g")
        self._next_page_key = self._key_setting("settings-key-next-page", "n")
        self._prev_page_key = self._key_setting("settings-key-prev-page", "p")
        self._save_key = self._key_setting("settings-key-save", "s")
        self._reset_key = self._key_setting("settings-key-reset", "d")
        self._search_key = self._key_setting("settings-key-search", "/")
        self._override_column = self._int_setting("settings-column-override-index", 4)
        self._reset_column = self._int_setting("settings-column-reset-index", 5)

    def compose(self) -> ComposeResult:
        with Vertical(id="extension-settings-page-viewport"):
            with Vertical(id="extension-settings-page-panel"):
                yield Breadcrumb(
                    screen_text("settings-breadcrumb-primary", "Extensions"),
                    screen_text("settings-breadcrumb-secondary", "Settings"),
                    id="settings-page-breadcrumb",
                )
                yield Static(
                    f"{self._extension_name} v{self._version} ({self._entry_point})",
                    id="settings-page-title",
                )
                yield Static(
                    screen_text(
                        "settings-hint",
                        "Up/Down row select, Enter/F2 toggles cell mode, Left/Right pick column, "
                        "Enter edits override cell, Esc exits mode, S saves, D resets, N/P pages.",
                    ),
                    id="settings-page-hint",
                )
                yield Input(
                    placeholder=screen_text(
                        "settings-search-placeholder",
                        "Search key path (example: providers.marketplace)",
                    ),
                    id="settings-page-search",
                )
                yield DataTable(id="settings-page-table")
                yield Static("", id="settings-page-pagination")
                yield Input(
                    placeholder=screen_text(
                        "settings-input-placeholder",
                        "Override value (YAML/JSON scalar or object)",
                    ),
                    id="settings-page-input",
                )
                yield Static("", id="settings-page-message")

    def on_mount(self) -> None:
        self._fit_workspace_bounds()
        self.call_after_refresh(self._fit_workspace_bounds)
        self.configure_screen_table(
            "settings-page-table",
            cursor_type="row",
            columns=(
                screen_text("settings-column-key", "Key"),
                screen_text("settings-column-type", "Type"),
                screen_text("settings-column-description", "Description"),
                screen_text("settings-column-default", "Default"),
                screen_text("settings-column-override", "Override"),
                screen_text("settings-column-reset", "Default"),
            ),
        )
        self.call_next(self._render_after_layout)
        self._focus_table()

    def _render_after_layout(self) -> None:
        self._sync_page_size_to_table()
        self._render_page()

    def on_resize(self, _event: Resize) -> None:
        self._fit_workspace_bounds()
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
        handled = (
            self._handle_input_focused_key(key)
            if input_focused
            else self._handle_table_key(key)
        )
        if handled:
            event.stop()

    def _handle_input_focused_key(self, key: str) -> bool:
        if key in {"enter", "return"}:
            self._save_selected(sync_from_table=False)
            self._focus_table()
            return True
        if key == "escape":
            self._focus_table()
            self._show_message(screen_text("settings-message-edit-cancelled", "edit cancelled"))
            return True
        return False

    def _handle_table_key(self, key: str) -> bool:
        if key == "escape":
            self._handle_escape_table_mode()
            return True

        simple_actions = {
            self._dismiss_key: self._close_screen,
            self._group_key: self._cycle_group_focus,
            self._next_page_key: self._next_page,
            self._prev_page_key: self._previous_page,
            self._save_key: lambda: self._save_selected(sync_from_table=True),
            self._reset_key: lambda: self._reset_selected(sync_from_table=True),
        }
        if key == self._search_key:
            self.query_one("#settings-page-search", Input).focus()
            return True
        action = simple_actions.get(key)
        if action is not None:
            action()
            return True

        if key in {"left", "right"} and self._table_mode == "cell":
            self._move_selected_column(1 if key == "right" else -1)
            return True
        if key in {"enter", "return"}:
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

    def on_data_table_row_highlighted(self, event) -> None:  # noqa: ANN001
        row_value = getattr(event, "cursor_row", None)
        if row_value is None:
            row_value = getattr(getattr(event, "coordinate", None), "row", -1)
        row = int(getattr(row_value, "value", row_value))
        self._sync_selected_from_table(row=row)

    def on_data_table_cell_highlighted(self, event) -> None:  # noqa: ANN001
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
        self._show_message(screen_text("settings-message-row-mode", "row mode"))

    def _set_cell_mode(self) -> None:
        table = self.query_one("#settings-page-table", DataTable)
        self._table_mode = "cell"
        table.cursor_type = "cell"
        row = max(0, int(getattr(table.cursor_coordinate, "row", 0)))
        max_column = self._table_max_column_index(table)
        self._selected_column = max(0, min(self._selected_column, max_column))
        table.move_cursor(row=row, column=self._selected_column)
        self._show_message(screen_text("settings-message-cell-mode", "cell mode"))

    def _enter_cell_mode_for_selected_row(self) -> None:
        editable_columns = self._editable_columns_for_selected_row()
        if not editable_columns:
            self._show_message(
                screen_text(
                    "settings-message-no-editable-fields",
                    "selected row has no editable fields",
                )
            )
            return
        self._selected_column = editable_columns[0]
        self._set_cell_mode()

    def _move_selected_column(self, delta: int) -> None:
        table = self.query_one("#settings-page-table", DataTable)
        row = max(0, int(getattr(table.cursor_coordinate, "row", 0)))
        editable_columns = self._editable_columns_for_selected_row()
        if not editable_columns:
            self._show_message(
                screen_text(
                    "settings-message-no-editable-fields",
                    "selected row has no editable fields",
                )
            )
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
        self._selected_column = int(
            getattr(table.cursor_coordinate, "column", self._selected_column)
        )
        if self._is_selected_column_editable():
            self._start_edit_selected()
            return
        if self._selected_column == self._reset_column:
            self._reset_selected()
            return
        self._show_message(
            screen_text("settings-message-read-only-cell", "selected cell is read-only")
        )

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
            screen_format(
                "settings-message-editing-override",
                "editing override for {key}",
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
                screen_format(
                    "settings-message-validation-failed",
                    "validation failed: {error}",
                    error=str(exc),
                )
            )
            return

        if self._selected_key in self._overrides and self._overrides[self._selected_key] == parsed:
            self._show_message(
                screen_format(
                    "settings-message-override-unchanged",
                    "override unchanged for {key}",
                    key=self._selected_key,
                )
            )
            return

        self._overrides[self._selected_key] = parsed
        self._session_dirty = True
        self.post_message(self.SettingUpdated(self._extension_name, self._selected_key, parsed))
        self._render_page()
        self._show_message(
            screen_format(
                "settings-message-override-saved",
                "saved override for {key}",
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
                screen_format(
                    "settings-message-default-active",
                    "default already active for {key}",
                    key=self._selected_key,
                )
            )
            return
        self._overrides.pop(self._selected_key, None)
        self._session_dirty = True
        self.post_message(self.SettingReset(self._extension_name, self._selected_key))
        self._render_page()
        self._show_message(
            screen_format(
                "settings-message-override-reset",
                "reset override for {key}",
                key=self._selected_key,
            )
        )

    def _close_screen(self) -> None:
        self.post_message(self.SessionClosed(self._extension_name, self._session_dirty))
        self.dismiss(None)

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
            screen_format(
                "settings-message-group-focus",
                "group focus: {group}",
                group=next_group,
            )
        )

    def _group_for_key(self, key: str) -> str:
        normalized = str(key or "").strip()
        if not normalized:
            return screen_text("settings-group-root", "root")
        if "." in normalized:
            return normalized.split(".", 1)[0]
        return screen_text("settings-group-root", "root")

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
            return screen_text("settings-type-unknown", "unknown")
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
        return text or screen_text("settings-missing-description", "(missing description)")

    def _focus_table(self) -> None:
        table = self.query_one("#settings-page-table", DataTable)
        table.focus()

    def _is_input_focused(self) -> bool:
        focused = self.focused
        return isinstance(focused, Input) and focused.id == "settings-page-input"

    def _pagination_state(self) -> PaginationState:
        return PaginationState(
            total_items=len(self._filtered_keys()),
            page_size=self._page_size,
            page_index=self._page_index,
        )

    def _fit_workspace_bounds(self) -> None:
        fit_modal_bounds = getattr(self.app, "_fit_workspace_modal_bounds", None)
        if callable(fit_modal_bounds):
            fit_modal_bounds(self)

    @staticmethod
    def _key_setting(element_id: str, default: str) -> str:
        return screen_text(element_id, default).strip().lower() or default

    @staticmethod
    def _int_setting(element_id: str, default: int) -> int:
        raw = screen_text(element_id, str(default)).strip()
        try:
            return int(raw)
        except ValueError:
            return default
