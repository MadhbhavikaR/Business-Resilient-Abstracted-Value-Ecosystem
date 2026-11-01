"""Tests for logs page screen module."""

from tui_shell.logs_page_screen import LogsPageScreen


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

    def test_cycle_sort_rotates_modes_and_resets_page(self) -> None:
        screen = LogsPageScreen(_entries(), page_size=2)
        rendered: list[str] = []
        screen._render_page = lambda: rendered.append(screen._sort_mode)  # type: ignore[method-assign]  # noqa: SLF001
        screen._page_index = 2  # noqa: SLF001

        screen._cycle_sort()  # noqa: SLF001
        screen._cycle_sort()  # noqa: SLF001
        screen._cycle_sort()  # noqa: SLF001

        assert rendered == ["timestamp_asc", "level_asc", "logger_asc"]
        assert screen._page_index == 0  # noqa: SLF001

    def test_filtered_entries_applies_query_and_sort_mode(self) -> None:
        screen = LogsPageScreen(_entries(), page_size=2)
        screen._search_query = "beta"  # noqa: SLF001
        screen._sort_mode = "timestamp_asc"  # noqa: SLF001

        filtered = screen._filtered_entries()  # noqa: SLF001

        assert len(filtered) == 1
        assert filtered[0]["logger"] == "beta"

    def test_toggle_detail_mode_loads_once_and_switches_source(self) -> None:
        calls = {"count": 0}

        def load_details() -> list[dict[str, str]]:
            calls["count"] += 1
            return [{"timestamp": "1", "level": "INFO", "logger": "detail", "message": "d"}]

        screen = LogsPageScreen(_entries(), page_size=2, detail_loader=load_details)
        screen._render_page = lambda: None  # type: ignore[method-assign]  # noqa: SLF001

        screen._toggle_detail_mode()  # noqa: SLF001
        first = screen._active_entries()  # noqa: SLF001
        screen._toggle_detail_mode()  # noqa: SLF001
        second = screen._active_entries()  # noqa: SLF001

        assert calls["count"] == 1
        assert first[0]["logger"] == "detail"
        assert second[0]["logger"] == "alpha"

    def test_page_entries_uses_page_index_and_page_size(self) -> None:
        screen = LogsPageScreen(_entries(), page_size=2)
        screen._sort_mode = "timestamp_asc"  # noqa: SLF001
        screen._page_index = 1  # noqa: SLF001

        page = screen._page_entries()  # noqa: SLF001

        assert len(page) == 1
        assert page[0]["logger"] == "gamma"
