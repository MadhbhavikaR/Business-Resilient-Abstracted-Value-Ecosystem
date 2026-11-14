"""Tests for notifications page screen module."""

from brave_tui.tui_dashboard.workspace.components.notifications.brave_tui_notifications_screen import (
    NotificationsPageScreen,
)


def _entries() -> list[dict[str, object]]:
    return [
        {
            "id": "n-1",
            "severity": "info",
            "text": "first message",
            "source": "ext-a",
            "read": False,
            "action_command": "",
            "created_at_epoch": 1.0,
        },
        {
            "id": "n-2",
            "severity": "warning",
            "text": "second message",
            "source": "ext-b",
            "read": False,
            "action_command": "/open",
            "created_at_epoch": 2.0,
        },
        {
            "id": "n-3",
            "severity": "error",
            "text": "third message",
            "source": "ext-c",
            "read": True,
            "action_command": "invalid",
            "created_at_epoch": 3.0,
        },
    ]


class TestNotificationsPageScreen:
    """Verify notifications page helper and action behavior."""

    def test_bsml_attribute_defaults_and_optional_overrides(self) -> None:
        screen = NotificationsPageScreen(
            _entries(),
            page_size=2,
            config_overrides={
                "data-key-dismiss": "x",
                "data-key-enter": "enter",
                "data-column-read-index": "2",
                "data-cursor-type": "cell",
            },
        )

        assert screen._dismiss_key == "x"
        assert screen._enter_keys == ["enter"]
        assert screen._read_column == 2
        assert screen._table_cursor_type == "cell"

    def test_sorted_filtered_and_page_entries(self) -> None:
        screen = NotificationsPageScreen(_entries(), page_size=2)

        screen._sort_mode = "received_desc"
        assert [item["id"] for item in screen._filtered_entries()] == ["n-3", "n-2", "n-1"]

        screen._search_query = "second"
        filtered = screen._filtered_entries()
        assert [item["id"] for item in filtered] == ["n-2"]

        screen._search_query = ""
        screen._page_index = 1
        page = screen._page_entries()
        assert [item["id"] for item in page] == ["n-1"]

    def test_sync_selected_from_table_sets_selected_id_when_row_in_bounds(self) -> None:
        screen = NotificationsPageScreen(_entries(), page_size=2)
        screen._sort_mode = "received_desc"
        screen._page_index = 0

        screen._sync_selected_from_table(row=1)

        assert screen._selected_id == "n-2"

    def test_toggle_selected_read_flips_state_and_emits_message(self) -> None:
        screen = NotificationsPageScreen(_entries(), page_size=2)
        posted: list[object] = []
        screen._sync_selected_from_table = lambda row=None: None  # type: ignore[method-assign]
        screen._set_message = lambda _text: None  # type: ignore[method-assign]
        screen._render_page = lambda: None  # type: ignore[method-assign]
        screen.post_message = lambda message: posted.append(message)  # type: ignore[method-assign]
        screen._selected_id = "n-1"

        screen._toggle_selected_read()

        assert screen._selected_item()["read"] is True  # type: ignore[index]
        assert len(posted) == 1
        assert isinstance(posted[0], NotificationsPageScreen.ReadToggled)

    def test_trigger_selected_action_respects_command_validation(self) -> None:
        screen = NotificationsPageScreen(_entries(), page_size=2)
        posted: list[object] = []
        messages: list[str] = []
        screen._sync_selected_from_table = lambda row=None: None  # type: ignore[method-assign]
        screen._set_message = lambda text: messages.append(text)  # type: ignore[method-assign]
        screen._render_page = lambda: None  # type: ignore[method-assign]
        screen.post_message = lambda message: posted.append(message)  # type: ignore[method-assign]

        screen._selected_id = "n-1"
        screen._trigger_selected_action()
        assert not posted

        screen._selected_id = "n-3"
        screen._trigger_selected_action()
        assert not posted

        screen._selected_id = "n-2"
        screen._trigger_selected_action()
        assert len(posted) == 2
        assert isinstance(posted[0], NotificationsPageScreen.ReadToggled)
        assert isinstance(posted[1], NotificationsPageScreen.ActionRequested)
        assert screen._selected_item()["read"] is True  # type: ignore[index]
