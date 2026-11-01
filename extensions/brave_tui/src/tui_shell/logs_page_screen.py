"""Paginated runtime activity screen for /logs command."""

from __future__ import annotations

from collections.abc import Callable

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key, Resize
from textual.screen import ModalScreen
from textual.widgets import DataTable, Input, Static
from tui_breadcrumbs.breadcrumb import Breadcrumb
from tui_components.table_screen import TableScreenScaffold
from tui_models.pagination_state import PaginationState
from tui_shell.screen_asset_loader import load_screen_css
from tui_shell.activity_screens_contract import screen_format, screen_text


class LogsPageScreen(TableScreenScaffold, ModalScreen[None]):
    """Displays captured runtime activity entries in a paginated/sortable table."""

    DEFAULT_CSS = load_screen_css("logs_page_screen.tcss")

    def __init__(
        self,
        entries: list[dict[str, str]],
        page_size: int | None = None,
        detail_loader: Callable[[], list[dict[str, str]]] | None = None,
    ) -> None:
        super().__init__(id="logs-page")
        self._entries = [dict(item) for item in entries]
        self._detail_loader = detail_loader
        self._detail_entries: list[dict[str, str]] = []
        self._detail_mode = False
        self._auto_page_size = page_size is None
        self._page_size = max(1, int(page_size)) if page_size is not None else 1
        self._page_index = 0
        self._search_query = ""
        self._sort_mode = "timestamp_desc"
        self._sort_order = self._csv_setting(
            "logs-sort-order",
            "timestamp_desc,timestamp_asc,level_asc,logger_asc",
        )
        self._dismiss_key = self._key_setting("logs-key-dismiss", "b")
        self._search_key = self._key_setting("logs-key-search", "/")
        self._sort_key = self._key_setting("logs-key-sort", "s")
        self._toggle_detail_key = self._key_setting("logs-key-toggle-detail", "d")
        self._next_page_key = self._key_setting("logs-key-next-page", "n")
        self._prev_page_key = self._key_setting("logs-key-prev-page", "p")
        if self._sort_mode not in self._sort_order and self._sort_order:
            self._sort_mode = self._sort_order[0]

    def compose(self) -> ComposeResult:
        with Vertical(id="logs-page-viewport"):
            with Vertical(id="logs-page-panel"):
                yield Breadcrumb(
                    screen_text("logs-breadcrumb-primary", "Logs"),
                    screen_text("logs-breadcrumb-secondary", "BRAVE Runtime"),
                    id="logs-page-breadcrumb",
                )
                yield Static(
                    screen_text("logs-title", "BRAVE Runtime Activity"),
                    id="logs-page-title",
                )
                yield Static(
                    screen_text(
                        "logs-hint",
                        "Search: / | Sort: S | D detail toggle | N/P pages | Arrow keys rows | "
                        "Esc/B back.",
                    ),
                    id="logs-page-hint",
                )
                yield Input(
                    placeholder=screen_text("logs-search-placeholder", "Search logs"),
                    id="logs-page-search",
                )
                yield DataTable(id="logs-page-table")
                yield Static("", id="logs-page-pagination")
                yield Static("", id="logs-page-message")

    def on_mount(self) -> None:
        self._fit_workspace_bounds()
        self.call_after_refresh(self._fit_workspace_bounds)
        table = self.configure_screen_table(
            "logs-page-table",
            cursor_type="row",
            columns=(
                screen_text("logs-column-timestamp", "Timestamp"),
                screen_text("logs-column-level", "Level"),
                screen_text("logs-column-logger", "Logger"),
                screen_text("logs-column-message", "Message"),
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
        if event.input.id != "logs-page-search":
            return
        self._search_query = event.value.strip().lower()
        self._page_index = 0
        self._render_page()

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if key in {"escape", self._dismiss_key}:
            self.dismiss(None)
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
        index = self._sort_order.index(self._sort_mode)
        self._sort_mode = self._sort_order[(index + 1) % len(self._sort_order)]
        self._page_index = 0
        self._render_page()

    def _filtered_entries(self) -> list[dict[str, str]]:
        ordered = self._sorted_entries(self._active_entries())
        if not self._search_query:
            return ordered
        query = self._search_query
        return [
            item
            for item in ordered
            if query in str(item.get("timestamp", "")).lower()
            or query in str(item.get("level", "")).lower()
            or query in str(item.get("logger", "")).lower()
            or query in str(item.get("message", "")).lower()
        ]

    def _sorted_entries(self, entries: list[dict[str, str]]) -> list[dict[str, str]]:
        if self._sort_mode == "timestamp_asc":
            return sorted(entries, key=lambda item: str(item.get("timestamp", "")))
        if self._sort_mode == "level_asc":
            return sorted(entries, key=lambda item: str(item.get("level", "")))
        if self._sort_mode == "logger_asc":
            return sorted(entries, key=lambda item: str(item.get("logger", "")))

        # Default: most recent first to match operator expectations.
        return list(reversed(entries))

    def _active_entries(self) -> list[dict[str, str]]:
        if self._detail_mode:
            return self._detail_entries
        return self._entries

    def _page_entries(self) -> list[dict[str, str]]:
        filtered = self._filtered_entries()
        if not filtered:
            return []
        start = self._page_index * self._page_size
        end = min(len(filtered), start + self._page_size)
        return filtered[start:end]

    def _sync_page_size_to_table(self) -> bool:
        return self.sync_page_size_to_table("logs-page-table")

    def _render_page(self) -> None:
        table = self.query_one("#logs-page-table", DataTable)
        table.clear(columns=False)

        page_entries = self._page_entries()
        if not page_entries:
            table.add_row(
                "-",
                "-",
                "-",
                screen_text("logs-empty-row-message", "No runtime activity captured yet"),
            )
            self._set_message(
                screen_text("logs-empty-detail-message", "No detailed file logs captured yet")
                if self._detail_mode
                else screen_text("logs-empty-message", "No runtime activity captured yet")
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
                screen_text("logs-source-detail", "file logs")
                if self._detail_mode
                else screen_text("logs-source-runtime", "runtime activity")
            )
            self._set_message(
                screen_format(
                    "logs-page-message",
                    "Showing {count} {source} entrie(s), sort={sort}",
                    count=len(page_entries),
                    source=source,
                    sort=self._sort_mode,
                )
            )

        self.update_pagination_text("logs-page-pagination")

    def _next_page(self) -> None:
        if not self.move_next_page():
            return
        self._render_page()

    def _previous_page(self) -> None:
        if not self.move_previous_page():
            return
        self._render_page()

    def _set_message(self, text: str) -> None:
        self.update_screen_message("logs-page-message", text)

    def _toggle_detail_mode(self) -> None:
        if not self._detail_mode and self._detail_loader is not None:
            self._detail_entries = [dict(item) for item in self._detail_loader()]
        self._detail_mode = not self._detail_mode
        self._page_index = 0
        self._render_page()

    def _pagination_state(self) -> PaginationState:
        filtered = self._filtered_entries()
        return PaginationState(
            total_items=len(filtered),
            page_size=self._page_size,
            page_index=self._page_index,
        )

    def _fit_workspace_bounds(self) -> None:
        fit_modal_bounds = getattr(self.app, "_fit_workspace_modal_bounds", None)
        if callable(fit_modal_bounds):
            fit_modal_bounds(self)

    @staticmethod
    def _csv_setting(element_id: str, default: str) -> list[str]:
        values = [item.strip() for item in screen_text(element_id, default).split(",")]
        return [value for value in values if value]

    @staticmethod
    def _key_setting(element_id: str, default: str) -> str:
        return screen_text(element_id, default).strip().lower() or default
