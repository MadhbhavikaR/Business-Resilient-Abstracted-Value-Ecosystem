"""Paginated runtime activity screen for /logs command."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key, Resize
from textual.widgets import DataTable, Input, Static
from brave_tui_sdk.bsml_screen_contract import BsmlScreenContract
from brave_tui_sdk.screen_components.breadcrump.breadcrump_screen import Breadcrumb
from brave_tui_sdk.screen_components.table.table_screen_scaffold_service import TableScreenScaffold
from brave_tui_sdk.workspace_activity_panel import WorkspaceActivityPanel
from brave_tui.tui_models.brave_tui_pagination_state import PaginationState
from brave_tui.tui_dashboard.workspace.components.logs.brave_tui_logs_controller import (
    LogsScreenViewController,
)
from brave_tui.tui_dashboard.workspace.components.logs.brave_tui_logs_model import LogsScreenModel
from brave_tui.tui_dashboard.workspace.components.logs.brave_tui_logs_service import LogsService

_SCREEN_CONTRACT = BsmlScreenContract.from_screen_file(
    __file__,
    fallback_bsml_files=(Path(__file__).resolve().parents[1] / "brave_tui_activity_screens.bsml",),
)
_SCREEN_CONFIG_ID = "logs-screen-content"


def screen_text(element_id: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_text(element_id, default)


def required_screen_text(element_id: str) -> str:
    return _SCREEN_CONTRACT.screen_text_required(element_id)


def required_screen_format(element_id: str, **values: str | int) -> str:
    return _SCREEN_CONTRACT.screen_format_required(element_id, **values)


def screen_attr(attr_name: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_attr(_SCREEN_CONFIG_ID, attr_name, default)


class LogsPageScreen(TableScreenScaffold, WorkspaceActivityPanel):
    """Displays captured runtime activity entries in a paginated/sortable table."""

    DEFAULT_CSS = _SCREEN_CONTRACT.required_css_text()

    def __init__(
        self,
        entries: list[dict[str, str]],
        page_size: int | None = None,
        detail_loader: Callable[[], list[dict[str, str]]] | None = None,
        *,
        config_overrides: dict[str, str] | None = None,
    ) -> None:
        super().__init__(id="logs-page")
        self._controller = LogsScreenViewController()
        self._service = LogsService()
        self._entries = [dict(item) for item in entries]
        self._detail_loader = detail_loader
        self._detail_entries: list[dict[str, str]] = []
        self._auto_page_size = page_size is None
        self._config_overrides = dict(config_overrides or {})
        self._table_cursor_type = self._config_value("data-cursor-type", "row")
        self._sort_order = self._service.csv_setting(
            self._config_value(
                "data-sort-order",
                "timestamp_desc,timestamp_asc,level_asc,logger_asc",
            )
        )
        self._dismiss_key = self._service.key_setting(
            self._config_value("data-key-dismiss", "b"),
            element_id="logs-key-dismiss",
        )
        self._search_key = self._service.key_setting(
            self._config_value("data-key-search", "/"),
            element_id="logs-key-search",
        )
        self._sort_key = self._service.key_setting(
            self._config_value("data-key-sort", "s"),
            element_id="logs-key-sort",
        )
        self._toggle_detail_key = self._service.key_setting(
            self._config_value("data-key-toggle-detail", "d"),
            element_id="logs-key-toggle-detail",
        )
        self._next_page_key = self._service.key_setting(
            self._config_value("data-key-next-page", "n"),
            element_id="logs-key-next-page",
        )
        self._prev_page_key = self._service.key_setting(
            self._config_value("data-key-prev-page", "p"),
            element_id="logs-key-prev-page",
        )
        self._escape_key = self._service.key_setting(
            self._config_value("data-key-escape", "escape"),
            element_id="logs-key-escape",
        )
        self._sort_specs = self._service.sort_specs_setting(
            self._config_value(
                "data-sort-specs",
                (
                    "timestamp_desc:timestamp:desc,timestamp_asc:timestamp:asc,"
                    "level_asc:level:asc,logger_asc:logger:asc"
                ),
            )
        )
        default_sort = "timestamp_desc"
        if default_sort not in self._sort_order and self._sort_order:
            default_sort = self._sort_order[0]
        self._state = LogsScreenModel(
            page_size=max(1, int(page_size)) if page_size is not None else 1,
            sort_mode=default_sort,
        )
        self._page_index = self._state.page_index
        self._page_size = self._state.page_size
        self._search_query = self._state.search_query
        self._sort_mode = self._state.sort_mode
        self._detail_mode = self._state.detail_mode

    def compose(self) -> ComposeResult:
        with Vertical(id="logs-page-viewport"):
            with Vertical(id="logs-page-panel"):
                yield Breadcrumb(
                    required_screen_text("logs-breadcrumb-primary"),
                    required_screen_text("logs-breadcrumb-secondary"),
                    widget_id="logs-page-breadcrumb",
                )
                yield Static(
                    required_screen_text("logs-title"),
                    id="logs-page-title",
                )
                yield Static(
                    required_screen_text("logs-hint"),
                    id="logs-page-hint",
                )
                yield Input(
                    placeholder=required_screen_text("logs-search-placeholder"),
                    id="logs-page-search",
                )
                yield DataTable(id="logs-page-table")
                yield Static("", id="logs-page-pagination")
                yield Static("", id="logs-page-message")

    def on_mount(self) -> None:
        table = self.configure_screen_table(
            "logs-page-table",
            cursor_type=self._table_cursor_type,
            columns=(
                required_screen_text("logs-column-timestamp"),
                required_screen_text("logs-column-level"),
                required_screen_text("logs-column-logger"),
                required_screen_text("logs-column-message"),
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
        if event.input.id != "logs-page-search":
            return
        self._state = self._controller.apply_search_query(self._state, event.value)
        self._page_index = self._state.page_index
        self._search_query = self._state.search_query
        self._render_page()

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if key in {self._escape_key, self._dismiss_key}:
            self.close_panel()
            event.stop()
            return
        if key == self._search_key:
            self.query_one("#logs-page-search", Input).focus()
            event.stop()
            return
        if key == self._sort_key:
            self._cycle_sort()
            event.stop()
            return
        if key == self._toggle_detail_key:
            self._toggle_detail_mode()
            event.stop()
            return
        if key == self._next_page_key:
            self._next_page()
            event.stop()
            return
        if key == self._prev_page_key:
            self._previous_page()
            event.stop()

    def _cycle_sort(self) -> None:
        if not self._sort_order:
            return
        next_sort = self._service.cycle_sort(self._sort_mode, self._sort_order)
        self._state = self._controller.apply_sort_mode(self._state, next_sort)
        self._page_index = self._state.page_index
        self._sort_mode = self._state.sort_mode
        self._render_page()

    def _filtered_entries(self) -> list[dict[str, str]]:
        ordered = self._sorted_entries(self._active_entries())
        return self._service.filtered_entries(ordered, search_query=self._search_query)

    def _sorted_entries(self, entries: list[dict[str, str]]) -> list[dict[str, str]]:
        return self._service.sorted_entries(
            entries,
            sort_mode=self._sort_mode,
            sort_specs=self._sort_specs,
        )

    def _active_entries(self) -> list[dict[str, str]]:
        if self._detail_mode:
            return self._detail_entries
        return self._entries

    def _page_entries(self) -> list[dict[str, str]]:
        filtered = self._filtered_entries()
        if not filtered:
            return []
        return self._service.paged_entries(
            filtered,
            page_index=self._page_index,
            page_size=self._page_size,
        )

    def _sync_page_size_to_table(self) -> bool:
        changed = self.sync_page_size_to_table("logs-page-table")
        if changed:
            self._state = self._controller.apply_page_size(self._state, self._page_size)
        return changed

    def _render_page(self) -> None:
        table = self.query_one("#logs-page-table", DataTable)
        table.clear(columns=False)

        page_entries = self._page_entries()
        if not page_entries:
            table.add_row(
                "-",
                "-",
                "-",
                required_screen_text("logs-empty-row-message"),
            )
            self._set_message(
                required_screen_text("logs-empty-detail-message")
                if self._detail_mode
                else required_screen_text("logs-empty-message")
            )
        else:
            for item in page_entries:
                table.add_row(
                    str(item.get("timestamp", "-")),
                    str(item.get("level", "-")),
                    str(item.get("logger", "-")),
                    str(item.get("message", "")),
                )
            source = (
                required_screen_text("logs-source-detail")
                if self._detail_mode
                else required_screen_text("logs-source-runtime")
            )
            self._set_message(
                required_screen_format(
                    "logs-page-message",
                    count=len(page_entries),
                    source=source,
                    sort=self._sort_mode,
                )
            )

        self.update_pagination_text("logs-page-pagination")

    def _next_page(self) -> None:
        if not self.move_next_page():
            return
        self._state = self._controller.apply_page_index(self._state, self._page_index)
        self._render_page()

    def _previous_page(self) -> None:
        if not self.move_previous_page():
            return
        self._state = self._controller.apply_page_index(self._state, self._page_index)
        self._render_page()

    def _set_message(self, text: str) -> None:
        self.update_screen_message("logs-page-message", text)

    def _toggle_detail_mode(self) -> None:
        if not self._detail_mode and self._detail_loader is not None:
            self._detail_entries = [dict(item) for item in self._detail_loader()]
        self._state = self._controller.toggle_detail_mode(self._state)
        self._page_index = self._state.page_index
        self._detail_mode = self._state.detail_mode
        self._render_page()

    def _pagination_state(self) -> PaginationState:
        filtered = self._filtered_entries()
        return PaginationState(
            total_items=len(filtered),
            page_size=self._page_size,
            page_index=self._page_index,
        )

    def _config_value(self, attr_name: str, default: str) -> str:
        override = self._config_overrides.get(attr_name, "").strip()
        if override:
            return override
        value = screen_attr(attr_name, default).strip()
        return value if value else default
