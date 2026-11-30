"""Tests for logs page screen module."""

from brave_tui.tui_dashboard.workspace.components.logs.brave_tui_logs_screen import LogsPageScreen


def _entries() -> list[dict[str, str]]:
    return [
        {
            "timestamp": "2026-10-30T10:00:00Z",
            "level": "INFO",
            "logger": "alpha",
            "message": "first event",
        },
        {
            "timestamp": "2026-10-30T10:01:00Z",
            "level": "WARN",
            "logger": "beta",
            "message": "second event",
        },
        {
            "timestamp": "2026-10-30T10:02:00Z",
            "level": "ERROR",
            "logger": "gamma",
            "message": "third event",
        },
    ]


class TestLogsPageScreen:
    """Verify logs page helper behavior."""

    def test_bsml_attribute_defaults_and_optional_overrides(self) -> None:
        screen = LogsPageScreen(
            _entries(),
            page_size=2,
            config_overrides={
                "data-key-dismiss": "x",
                "data-cursor-type": "cell",
                "data-sort-order": "logger_asc",
            },
        )

        assert screen._dismiss_key == "x"
        assert screen._table_cursor_type == "cell"
        assert screen._sort_order == ["logger_asc"]

    def test_cycle_sort_rotates_modes_and_resets_page(self) -> None:
        screen = LogsPageScreen(_entries(), page_size=2)
        rendered: list[str] = []
        screen._render_page = lambda: rendered.append(screen._sort_mode)  # type: ignore[method-assign]
        screen._page_index = 2

        screen._cycle_sort()
        screen._cycle_sort()
        screen._cycle_sort()

        assert rendered == ["timestamp_asc", "level_asc", "logger_asc"]
        assert screen._page_index == 0

    def test_filtered_entries_applies_query_and_sort_mode(self) -> None:
        screen = LogsPageScreen(_entries(), page_size=2)
        screen._search_query = "beta"
        screen._sort_mode = "timestamp_asc"

        filtered = screen._filtered_entries()

        assert len(filtered) == 1
        assert filtered[0]["logger"] == "beta"

    def test_toggle_detail_mode_loads_once_and_switches_source(self) -> None:
        calls = {"count": 0}

        def load_details() -> list[dict[str, str]]:
            calls["count"] += 1
            return [{"timestamp": "1", "level": "INFO", "logger": "detail", "message": "d"}]

        screen = LogsPageScreen(_entries(), page_size=2, detail_loader=load_details)
        screen._render_page = lambda: None  # type: ignore[method-assign]

        screen._toggle_detail_mode()
        first = screen._active_entries()
        screen._toggle_detail_mode()
        second = screen._active_entries()

        assert calls["count"] == 1
        assert first[0]["logger"] == "detail"
        assert second[0]["logger"] == "alpha"

    def test_page_entries_uses_page_index_and_page_size(self) -> None:
        screen = LogsPageScreen(_entries(), page_size=2)
        screen._sort_mode = "timestamp_asc"
        screen._page_index = 1

        page = screen._page_entries()

        assert len(page) == 1
        assert page[0]["logger"] == "gamma"
