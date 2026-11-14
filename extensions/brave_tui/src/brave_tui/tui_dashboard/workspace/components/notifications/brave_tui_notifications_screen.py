"""Interactive notifications table with pagination, search, and sort."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.css.query import NoMatches
from textual.events import Key, Resize
from textual.message import Message
from textual.widgets import DataTable, Input, Static
from brave_tui_sdk.bsml_screen_contract import BsmlScreenContract
from brave_tui_sdk.screen_components.breadcrump.breadcrump_screen import Breadcrumb
from brave_tui_sdk.screen_components.table.table_screen_scaffold_service import TableScreenScaffold
from brave_tui_sdk.workspace_activity_panel import WorkspaceActivityPanel
from brave_tui.tui_models.brave_tui_pagination_state import PaginationState
from brave_tui.tui_dashboard.workspace.components.notifications.brave_tui_notifications_controller import (
    NotificationsScreenViewController,
)
from brave_tui.tui_dashboard.workspace.components.notifications.brave_tui_notifications_model import (
    NotificationsScreenModel,
)
from brave_tui.tui_dashboard.workspace.components.notifications.brave_tui_notifications_service import (
    NotificationsService,
)

_SCREEN_CONTRACT = BsmlScreenContract.from_screen_file(
    __file__,
    fallback_bsml_files=(Path(__file__).resolve().parents[1] / "brave_tui_activity_screens.bsml",),
)
_SCREEN_CONFIG_ID = "notifications-screen-content"


def screen_text(element_id: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_text(element_id, default)


def required_screen_text(element_id: str) -> str:
    return _SCREEN_CONTRACT.screen_text_required(element_id)


def required_screen_format(element_id: str, **values: str | int) -> str:
    return _SCREEN_CONTRACT.screen_format_required(element_id, **values)


def screen_attr(attr_name: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_attr(_SCREEN_CONFIG_ID, attr_name, default)


class NotificationsPageScreen(TableScreenScaffold, WorkspaceActivityPanel):
    """Displays notifications in a searchable, sortable paginated table."""

    DEFAULT_CSS = _SCREEN_CONTRACT.required_css_text()

    class ReadToggled(Message):
        """Raised when read state for one notification is toggled."""

        def __init__(self, notification_id: str, read: bool) -> None:
            super().__init__()
            self.notification_id = notification_id
            self.read = read

    class ActionRequested(Message):
        """Raised when a row action command should be executed."""

        def __init__(self, notification_id: str, command: str) -> None:
            super().__init__()
            self.notification_id = notification_id
            self.command = command

    def __init__(
        self,
        entries: list[dict[str, object]],
        page_size: int | None = None,
        *,
        config_overrides: dict[str, str] | None = None,
    ) -> None:
        super().__init__(id="notifications-page")
        self._controller = NotificationsScreenViewController()
        self._service = NotificationsService()
        self._entries = [dict(item) for item in entries]
        self._auto_page_size = page_size is None
        self._page_size = max(1, int(page_size)) if page_size is not None else 1
        self._page_index = 0
        self._search_query = ""
        self._sort_mode = "received_desc"
        self._selected_id = str(self._entries[0].get("id", "")) if self._entries else ""
        self._table_mode = "row"
        self._selected_column = 0
        self._config_overrides = dict(config_overrides or {})
        self._table_cursor_type = self._config_value("data-cursor-type", "row")
        self._sort_order = self._service.csv_setting(
            self._config_value(
                "data-sort-order",
                "received_desc,received_asc,source_asc,severity_asc,read_asc",
            )
        )
        self._dismiss_key = self._service.key_setting(
            self._config_value("data-key-dismiss", "b"),
            element_id="notifications-key-dismiss",
        )
        self._search_key = self._service.key_setting(
            self._config_value("data-key-search", "/"),
            element_id="notifications-key-search",
        )
        self._sort_key = self._service.key_setting(
            self._config_value("data-key-sort", "s"),
            element_id="notifications-key-sort",
        )
        self._next_page_key = self._service.key_setting(
            self._config_value("data-key-next-page", "n"),
            element_id="notifications-key-next-page",
        )
        self._prev_page_key = self._service.key_setting(
            self._config_value("data-key-prev-page", "p"),
            element_id="notifications-key-prev-page",
        )
        self._toggle_read_key = self._service.key_setting(
            self._config_value("data-key-toggle-read", "r"),
            element_id="notifications-key-toggle-read",
        )
        self._escape_key = self._service.key_setting(
            self._config_value("data-key-escape", "escape"),
            element_id="notifications-key-escape",
        )
        self._left_key = self._service.key_setting(
            self._config_value("data-key-left", "left"),
            element_id="notifications-key-left",
        )
        self._right_key = self._service.key_setting(
            self._config_value("data-key-right", "right"),
            element_id="notifications-key-right",
        )
        self._enter_keys = self._service.csv_setting(self._config_value("data-key-enter", "enter,return"))
        self._cell_mode_key = self._service.key_setting(
            self._config_value("data-key-cell-mode", "f2"),
            element_id="notifications-key-cell-mode",
        )
        self._read_column = self._service.int_setting(
            self._config_value("data-column-read-index", "3"),
            element_id="notifications-column-read-index",
        )
        self._action_column = self._service.int_setting(
            self._config_value("data-column-action-index", "4"),
            element_id="notifications-column-action-index",
        )
        self._sort_specs = self._service.sort_specs_setting(
            self._config_value(
                "data-sort-specs",
                (
                    "received_desc:created_at_epoch:desc,received_asc:created_at_epoch:asc,"
                    "source_asc:source:asc,severity_asc:severity:asc,read_asc:read:asc"
                ),
            )
        )
        if self._sort_mode not in self._sort_order and self._sort_order:
            self._sort_mode = self._sort_order[0]
        self._state = NotificationsScreenModel(
            page_index=self._page_index,
            page_size=self._page_size,
            search_query=self._search_query,
            sort_mode=self._sort_mode,
            selected_id=self._selected_id,
            table_mode=self._table_mode,
            selected_column=self._selected_column,
        )

    def compose(self) -> ComposeResult:
        with Vertical(id="notifications-page-viewport"):
            with Vertical(id="notifications-page-panel"):
                yield Breadcrumb(
                    required_screen_text("notifications-breadcrumb-primary"),
                    required_screen_text("notifications-breadcrumb-secondary"),
                    widget_id="notifications-page-breadcrumb",
                )
                yield Static(
                    required_screen_text("notifications-title"),
                    id="notifications-page-title",
                )
                yield Static(
                    required_screen_text("notifications-hint"),
                    id="notifications-page-hint",
                )
                yield Input(
                    placeholder=required_screen_text("notifications-search-placeholder"),
                    id="notifications-page-search",
                )
                yield DataTable(id="notifications-page-table")
                yield Static("", id="notifications-page-pagination")
                yield Static("", id="notifications-page-message")

    def on_mount(self) -> None:
        table = self.configure_screen_table(
            "notifications-page-table",
            cursor_type=self._table_cursor_type,
            columns=(
                required_screen_text("notifications-column-received-at"),
                required_screen_text("notifications-column-notification"),
                required_screen_text("notifications-column-source"),
                required_screen_text("notifications-column-read"),
                required_screen_text("notifications-column-action"),
            ),
        )
        self.call_next(self._render_after_layout)
        table.focus()

    def _render_after_layout(self) -> None:
        self._sync_page_size_to_table()
        self._render_page()

    def on_resize(self, _event: Resize) -> None:
        if self._sync_page_size_to_table():
            self._render_page()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "notifications-page-search":
            return
        self._apply_state(self._controller.apply_search_query(self._state, event.value))
        self._render_page()

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if self._handle_key_action(key):
            event.stop()

    def _handle_key_action(self, key: str) -> bool:
        if key == self._escape_key:
            if self._table_mode == "cell":
                self._set_row_mode()
            else:
                self.close_panel()
            return True

        basic_actions = {
            self._dismiss_key: self.close_panel,
            self._search_key: lambda: self.query_one("#notifications-page-search", Input).focus(),
            self._sort_key: self._cycle_sort,
            self._next_page_key: self._next_page,
            self._prev_page_key: self._previous_page,
            self._toggle_read_key: self._toggle_selected_read,
            self._cell_mode_key: self.action_start_cell_mode,
        }
        action = basic_actions.get(key)
        if action is not None:
            action()
            return True

        if key in {self._left_key, self._right_key} and self._table_mode == "cell":
            self._move_selected_column(1 if key == self._right_key else -1)
            return True
        if key in self._enter_keys:
            if self._table_mode == "row":
                self._enter_cell_mode_for_selected_row()
            else:
                self._activate_selected_cell()
            return True
        return False

    def action_start_cell_mode(self) -> None:
        if self._table_mode == "row":
            self._enter_cell_mode_for_selected_row()
            return
        self._activate_selected_cell()

    def on_data_table_row_selected(self, _event: DataTable.RowSelected) -> None:
        row_value = getattr(_event, "cursor_row", None)
        if row_value is None:
            row_value = getattr(getattr(_event, "coordinate", None), "row", -1)
        row = int(getattr(row_value, "value", row_value))
        self._sync_selected_from_table(row=row)

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        row = int(getattr(event.coordinate, "row", -1))
        column = int(getattr(event.coordinate, "column", 0))
        self._apply_state(self._controller.apply_selected_column(self._state, column))
        self._sync_selected_from_table(row=row)
        self._set_cell_mode()
        column = int(getattr(event.coordinate, "column", -1))
        if column == self._read_column:
            self._toggle_selected_read()
            return
        if column == self._action_column:
            self._trigger_selected_action()

    def _cycle_sort(self) -> None:
        if not self._sort_order:
            return
        next_sort = self._service.cycle_sort(self._sort_mode, self._sort_order)
        self._apply_state(self._controller.apply_sort_mode(self._state, next_sort))
        self._render_page()

    def _sorted_entries(self) -> list[dict[str, object]]:
        return self._service.sorted_entries(
            self._entries,
            sort_mode=self._sort_mode,
            sort_specs=self._sort_specs,
        )

    def _filtered_entries(self) -> list[dict[str, object]]:
        ordered = self._sorted_entries()
        return self._service.filtered_entries(ordered, search_query=self._search_query)

    def _page_entries(self) -> list[dict[str, object]]:
        filtered = self._filtered_entries()
        if not filtered:
            return []
        return self._service.paged_entries(
            filtered,
            page_index=self._page_index,
            page_size=self._page_size,
        )

    def _sync_page_size_to_table(self) -> bool:
        changed = self.sync_page_size_to_table("notifications-page-table")
        if changed:
            self._apply_state(self._controller.apply_page_size(self._state, self._page_size))
        return changed

    def _render_page(self) -> None:
        table = self.query_one("#notifications-page-table", DataTable)
        table.clear(columns=False)

        page_entries = self._page_entries()
        if not page_entries:
            table.add_row(
                "-",
                required_screen_text("notifications-empty-row"),
                "-",
                "-",
                "-",
            )
            self._set_message(required_screen_text("notifications-empty-message"))
        else:
            for item in page_entries:
                item_id = str(item.get("id", ""))
                read = bool(item.get("read", False))
                action = str(item.get("action_command", "") or "")
                action_text = action if action else "-"
                table.add_row(
                    self._format_epoch(float(item.get("created_at_epoch", 0.0) or 0.0)),
                    self._row_text(item),
                    str(item.get("source", required_screen_text("notifications-source-unknown"))),
                    required_screen_text("notifications-read-yes")
                    if read
                    else required_screen_text("notifications-read-no"),
                    action_text,
                    key=item_id,
                )

            if self._selected_id:
                for index, item in enumerate(page_entries):
                    if str(item.get("id", "")) == self._selected_id:
                        table.move_cursor(row=index, column=0)
                        break

            self._set_message(
                required_screen_format(
                    "notifications-page-message",
                    count=len(page_entries),
                    sort=self._sort_mode,
                )
            )

        self.update_pagination_text("notifications-page-pagination")

    def _row_text(self, item: dict[str, object]) -> str:
        severity = str(item.get("severity", "info")).upper()
        text = str(item.get("text", ""))
        return f"[{severity}] {text}"

    def _format_epoch(self, created_at_epoch: float) -> str:
        if created_at_epoch <= 0:
            return "-"
        value = datetime.fromtimestamp(created_at_epoch).astimezone()
        return value.strftime("%Y-%m-%d %H:%M:%S %Z")

    def _sync_selected_from_table(self, row: int | None = None) -> None:
        if not self._entries:
            self._apply_state(self._controller.apply_selected_id(self._state, ""))
            return

        if row is None:
            try:
                table = self.query_one("#notifications-page-table", DataTable)
            except NoMatches:
                return
            row = int(getattr(table.cursor_coordinate, "row", 0))
        page_entries = self._page_entries()
        if row < 0 or row >= len(page_entries):
            return

        selected_id = str(page_entries[row].get("id", ""))
        self._apply_state(self._controller.apply_selected_id(self._state, selected_id))

    def _selected_item(self) -> dict[str, object] | None:
        if not self._selected_id:
            return None
        for item in self._entries:
            if str(item.get("id", "")) == self._selected_id:
                return item
        return None

    def _set_row_mode(self) -> None:
        self._apply_state(self._controller.apply_table_mode(self._state, "row"))
        self._apply_state(self._controller.apply_selected_column(self._state, 0))
        table = self.query_one("#notifications-page-table", DataTable)
        table.cursor_type = "row"
        self._set_message(required_screen_text("notifications-row-mode"))

    def _set_cell_mode(self) -> None:
        table = self.query_one("#notifications-page-table", DataTable)
        self._apply_state(self._controller.apply_table_mode(self._state, "cell"))
        table.cursor_type = "cell"
        row = max(0, int(getattr(table.cursor_coordinate, "row", 0)))
        max_column = self._table_max_column_index(table)
        selected_column = max(0, min(self._selected_column, max_column))
        self._apply_state(self._controller.apply_selected_column(self._state, selected_column))
        table.move_cursor(row=row, column=self._selected_column)
        self._set_message(required_screen_text("notifications-cell-mode"))

    def _enter_cell_mode_for_selected_row(self) -> None:
        editable_columns = self._editable_columns_for_selected_row()
        if not editable_columns:
            self._set_message(required_screen_text("notifications-no-editable-fields"))
            return
        self._apply_state(self._controller.apply_selected_column(self._state, editable_columns[0]))
        self._set_cell_mode()

    def _editable_columns_for_selected_row(self) -> list[int]:
        selected = self._selected_item()
        if selected is None:
            return []
        columns = [self._read_column]
        action = str(selected.get("action_command", "") or "").strip()
        if action:
            columns.append(self._action_column)
        return columns

    def _move_selected_column(self, delta: int) -> None:
        table = self.query_one("#notifications-page-table", DataTable)
        row = max(0, int(getattr(table.cursor_coordinate, "row", 0)))
        editable_columns = self._editable_columns_for_selected_row()
        if not editable_columns:
            self._set_message(required_screen_text("notifications-no-editable-fields"))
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
        self._apply_state(self._controller.apply_selected_column(self._state, next_column))
        table.move_cursor(row=row, column=self._selected_column)

    def _activate_selected_cell(self) -> None:
        table = self.query_one("#notifications-page-table", DataTable)
        selected_column = int(getattr(table.cursor_coordinate, "column", self._selected_column))
        self._apply_state(self._controller.apply_selected_column(self._state, selected_column))
        if self._selected_column == self._read_column:
            self._toggle_selected_read()
            return
        if self._selected_column == self._action_column:
            self._trigger_selected_action()
            return
        self._set_message(required_screen_text("notifications-read-only-cell"))

    def _table_max_column_index(self, table: DataTable) -> int:
        columns = list(getattr(table, "columns", []))
        return max(0, len(columns) - 1)

    def _toggle_selected_read(self) -> None:
        self._sync_selected_from_table()
        selected = self._selected_item()
        if selected is None:
            return

        next_read = not bool(selected.get("read", False))
        selected["read"] = next_read
        self.post_message(self.ReadToggled(str(selected.get("id", "")), next_read))
        state = (
            required_screen_text("notifications-state-read")
            if next_read
            else required_screen_text("notifications-state-unread")
        )
        self._set_message(
            required_screen_format(
                "notifications-marked-state",
                state=state,
            )
        )
        self._render_page()

    def _trigger_selected_action(self) -> None:
        self._sync_selected_from_table()
        selected = self._selected_item()
        if selected is None:
            return

        command = str(selected.get("action_command", "") or "").strip()
        if not command:
            self._set_message(required_screen_text("notifications-no-action-command"))
            return
        if not command.startswith("/"):
            self._set_message(required_screen_text("notifications-action-command-invalid"))
            return

        selected["read"] = True
        self.post_message(self.ReadToggled(str(selected.get("id", "")), True))
        self.post_message(self.ActionRequested(str(selected.get("id", "")), command))
        self._set_message(
            required_screen_format(
                "notifications-action-requested",
                command=command,
            )
        )
        self._render_page()

    def _next_page(self) -> None:
        if not self.move_next_page():
            return
        self._apply_state(self._controller.apply_page_index(self._state, self._page_index))
        self._render_page()

    def _previous_page(self) -> None:
        if not self.move_previous_page():
            return
        self._apply_state(self._controller.apply_page_index(self._state, self._page_index))
        self._render_page()

    def _set_message(self, text: str) -> None:
        self.update_screen_message("notifications-page-message", text)

    def _pagination_state(self) -> PaginationState:
        filtered = self._filtered_entries()
        return PaginationState(
            total_items=len(filtered),
            page_size=self._page_size,
            page_index=self._page_index,
        )

    def _apply_state(self, state: NotificationsScreenModel) -> None:
        self._state = state
        self._page_index = state.page_index
        self._page_size = state.page_size
        self._search_query = state.search_query
        self._sort_mode = state.sort_mode
        self._selected_id = state.selected_id
        self._table_mode = state.table_mode
        self._selected_column = state.selected_column

    def _config_value(self, attr_name: str, default: str) -> str:
        override = self._config_overrides.get(attr_name, "").strip()
        if override:
            return override
        value = screen_attr(attr_name, default).strip()
        return value if value else default
