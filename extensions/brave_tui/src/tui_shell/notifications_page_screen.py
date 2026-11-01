"""Interactive notifications table with pagination, search, and sort."""

from __future__ import annotations

from datetime import datetime

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.css.query import NoMatches
from textual.events import Key, Resize
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import DataTable, Input, Static
from tui_breadcrumbs.breadcrumb import Breadcrumb
from tui_components.table_screen import TableScreenScaffold
from tui_models.pagination_state import PaginationState
from tui_shell.screen_asset_loader import load_screen_css
from tui_shell.activity_screens_contract import screen_format, screen_text


class NotificationsPageScreen(TableScreenScaffold, ModalScreen[None]):
    """Displays notifications in a searchable, sortable paginated table."""

    BINDINGS = [("f2", "start_cell_mode", "Cell Mode")]

    DEFAULT_CSS = load_screen_css("notifications_page_screen.tcss")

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

    def __init__(self, entries: list[dict[str, object]], page_size: int | None = None) -> None:
        super().__init__(id="notifications-page")
        self._entries = [dict(item) for item in entries]
        self._auto_page_size = page_size is None
        self._page_size = max(1, int(page_size)) if page_size is not None else 1
        self._page_index = 0
        self._search_query = ""
        self._sort_mode = "received_desc"
        self._selected_id = str(self._entries[0].get("id", "")) if self._entries else ""
        self._table_mode = "row"
        self._selected_column = 0
        self._sort_order = self._csv_setting(
            "notifications-sort-order",
            "received_desc,received_asc,source_asc,severity_asc,read_asc",
        )
        self._dismiss_key = self._key_setting("notifications-key-dismiss", "b")
        self._search_key = self._key_setting("notifications-key-search", "/")
        self._sort_key = self._key_setting("notifications-key-sort", "s")
        self._next_page_key = self._key_setting("notifications-key-next-page", "n")
        self._prev_page_key = self._key_setting("notifications-key-prev-page", "p")
        self._toggle_read_key = self._key_setting("notifications-key-toggle-read", "r")
        self._read_column = self._int_setting("notifications-column-read-index", 3)
        self._action_column = self._int_setting("notifications-column-action-index", 4)
        if self._sort_mode not in self._sort_order and self._sort_order:
            self._sort_mode = self._sort_order[0]

    def compose(self) -> ComposeResult:
        with Vertical(id="notifications-page-viewport"):
            with Vertical(id="notifications-page-panel"):
                yield Breadcrumb(
                    screen_text("notifications-breadcrumb-primary", "Notifications"),
                    screen_text("notifications-breadcrumb-secondary", "Center"),
                    id="notifications-page-breadcrumb",
                )
                yield Static(
                    screen_text("notifications-title", "Notification Center"),
                    id="notifications-page-title",
                )
                yield Static(
                    screen_text(
                        "notifications-hint",
                        "Up/Down row select, Enter/F2 toggles cell mode, Left/Right pick editable "
                        "field, "
                        "Enter activates field, Esc exits mode, / search, S sort, N/P pages.",
                    ),
                    id="notifications-page-hint",
                )
                yield Input(
                    placeholder=screen_text(
                        "notifications-search-placeholder",
                        "Search notifications",
                    ),
                    id="notifications-page-search",
                )
                yield DataTable(id="notifications-page-table")
                yield Static("", id="notifications-page-pagination")
                yield Static("", id="notifications-page-message")

    def on_mount(self) -> None:
        self._fit_workspace_bounds()
        self.call_after_refresh(self._fit_workspace_bounds)
        table = self.configure_screen_table(
            "notifications-page-table",
            cursor_type="row",
            columns=(
                screen_text("notifications-column-received-at", "Received At"),
                screen_text("notifications-column-notification", "Notification"),
                screen_text("notifications-column-source", "Source"),
                screen_text("notifications-column-read", "Read"),
                screen_text("notifications-column-action", "Action"),
            ),
        )
        self.call_next(self._render_after_layout)
        table.focus()

    def _render_after_layout(self) -> None:
        self._sync_page_size_to_table()
        self._render_page()

    def on_resize(self, _event: Resize) -> None:
        self._fit_workspace_bounds()
        if self._sync_page_size_to_table():
            self._render_page()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "notifications-page-search":
            return
        self._search_query = event.value.strip().lower()
        self._page_index = 0
        self._render_page()

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if self._handle_key_action(key):
            event.stop()

    def _handle_key_action(self, key: str) -> bool:
        if key == "escape":
            if self._table_mode == "cell":
                self._set_row_mode()
            else:
                self.dismiss(None)
            return True

        basic_actions = {
            self._dismiss_key: lambda: self.dismiss(None),
            self._search_key: lambda: self.query_one("#notifications-page-search", Input).focus(),
            self._sort_key: self._cycle_sort,
            self._next_page_key: self._next_page,
            self._prev_page_key: self._previous_page,
            self._toggle_read_key: self._toggle_selected_read,
        }
        action = basic_actions.get(key)
        if action is not None:
            action()
            return True

        if key in {"left", "right"} and self._table_mode == "cell":
            self._move_selected_column(1 if key == "right" else -1)
            return True
        if key in {"enter", "return"}:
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
        self._selected_column = int(getattr(event.coordinate, "column", 0))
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
        index = self._sort_order.index(self._sort_mode)
        self._sort_mode = self._sort_order[(index + 1) % len(self._sort_order)]
        self._page_index = 0
        self._render_page()

    def _sorted_entries(self) -> list[dict[str, object]]:
        if self._sort_mode == "received_asc":
            return sorted(
                self._entries,
                key=lambda item: float(item.get("created_at_epoch", 0.0) or 0.0),
            )
        if self._sort_mode == "source_asc":
            return sorted(self._entries, key=lambda item: str(item.get("source", "")))
        if self._sort_mode == "severity_asc":
            return sorted(self._entries, key=lambda item: str(item.get("severity", "")))
        if self._sort_mode == "read_asc":
            return sorted(self._entries, key=lambda item: bool(item.get("read", False)))
        return sorted(
            self._entries,
            key=lambda item: float(item.get("created_at_epoch", 0.0) or 0.0),
            reverse=True,
        )

    def _filtered_entries(self) -> list[dict[str, object]]:
        ordered = self._sorted_entries()
        if not self._search_query:
            return ordered
        query = self._search_query
        return [
            item
            for item in ordered
            if query in str(item.get("severity", "")).lower()
            or query in str(item.get("text", "")).lower()
            or query in str(item.get("source", "")).lower()
            or query in str(item.get("action_command", "")).lower()
        ]

    def _page_entries(self) -> list[dict[str, object]]:
        filtered = self._filtered_entries()
        if not filtered:
            return []
        start = self._page_index * self._page_size
        end = min(len(filtered), start + self._page_size)
        return filtered[start:end]

    def _sync_page_size_to_table(self) -> bool:
        return self.sync_page_size_to_table("notifications-page-table")

    def _render_page(self) -> None:
        table = self.query_one("#notifications-page-table", DataTable)
        table.clear(columns=False)

        page_entries = self._page_entries()
        if not page_entries:
            table.add_row(
                "-",
                screen_text("notifications-empty-row", "No notifications"),
                "-",
                "-",
                "-",
            )
            self._set_message(
                screen_text("notifications-empty-message", "No notifications to show")
            )
        else:
            for item in page_entries:
                item_id = str(item.get("id", ""))
                read = bool(item.get("read", False))
                action = str(item.get("action_command", "") or "")
                action_text = action if action else "-"
                table.add_row(
                    self._format_epoch(float(item.get("created_at_epoch", 0.0) or 0.0)),
                    self._row_text(item),
                    str(item.get("source", screen_text("notifications-source-unknown", "unknown"))),
                    screen_text("notifications-read-yes", "yes")
                    if read
                    else screen_text("notifications-read-no", "no"),
                    action_text,
                    key=item_id,
                )

            if self._selected_id:
                for index, item in enumerate(page_entries):
                    if str(item.get("id", "")) == self._selected_id:
                        table.move_cursor(row=index, column=0)
                        break

            self._set_message(
                screen_format(
                    "notifications-page-message",
                    "Showing {count} notification(s), sort={sort}",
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
            self._selected_id = ""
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

        self._selected_id = str(page_entries[row].get("id", ""))

    def _selected_item(self) -> dict[str, object] | None:
        if not self._selected_id:
            return None
        for item in self._entries:
            if str(item.get("id", "")) == self._selected_id:
                return item
        return None

    def _set_row_mode(self) -> None:
        self._table_mode = "row"
        self._selected_column = 0
        table = self.query_one("#notifications-page-table", DataTable)
        table.cursor_type = "row"
        self._set_message(screen_text("notifications-row-mode", "row mode"))

    def _set_cell_mode(self) -> None:
        table = self.query_one("#notifications-page-table", DataTable)
        self._table_mode = "cell"
        table.cursor_type = "cell"
        row = max(0, int(getattr(table.cursor_coordinate, "row", 0)))
        max_column = self._table_max_column_index(table)
        self._selected_column = max(0, min(self._selected_column, max_column))
        table.move_cursor(row=row, column=self._selected_column)
        self._set_message(screen_text("notifications-cell-mode", "cell mode"))

    def _enter_cell_mode_for_selected_row(self) -> None:
        editable_columns = self._editable_columns_for_selected_row()
        if not editable_columns:
            self._set_message(
                screen_text(
                    "notifications-no-editable-fields",
                    "selected row has no editable fields",
                )
            )
            return
        self._selected_column = editable_columns[0]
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
            self._set_message(
                screen_text(
                    "notifications-no-editable-fields",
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
        table = self.query_one("#notifications-page-table", DataTable)
        self._selected_column = int(
            getattr(table.cursor_coordinate, "column", self._selected_column)
        )
        if self._selected_column == self._read_column:
            self._toggle_selected_read()
            return
        if self._selected_column == self._action_column:
            self._trigger_selected_action()
            return
        self._set_message(screen_text("notifications-read-only-cell", "selected cell is read-only"))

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
            screen_text("notifications-state-read", "read")
            if next_read
            else screen_text("notifications-state-unread", "unread")
        )
        self._set_message(
            screen_format(
                "notifications-marked-state",
                "Marked notification as {state}",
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
            self._set_message(
                screen_text(
                    "notifications-no-action-command",
                    "No action command for selected notification",
                )
            )
            return
        if not command.startswith("/"):
            self._set_message(
                screen_text(
                    "notifications-action-command-invalid",
                    "Action command must start with '/'",
                )
            )
            return

        selected["read"] = True
        self.post_message(self.ReadToggled(str(selected.get("id", "")), True))
        self.post_message(self.ActionRequested(str(selected.get("id", "")), command))
        self._set_message(
            screen_format(
                "notifications-action-requested",
                "Action requested: {command}",
                command=command,
            )
        )
        self._render_page()

    def _next_page(self) -> None:
        if not self.move_next_page():
            return
        self._render_page()

    def _previous_page(self) -> None:
        if not self.move_previous_page():
            return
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

    @staticmethod
    def _csv_setting(element_id: str, default: str) -> list[str]:
        values = [item.strip() for item in screen_text(element_id, default).split(",")]
        return [value for value in values if value]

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

    def _fit_workspace_bounds(self) -> None:
        fit_modal_bounds = getattr(self.app, "_fit_workspace_modal_bounds", None)
        if callable(fit_modal_bounds):
            fit_modal_bounds(self)
