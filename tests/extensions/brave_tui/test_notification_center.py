"""Tests for notification center model module."""

from tui_notifications.notification_center import NotificationCenterModel


class _StoreStub:
    def __init__(self, items: list[dict[str, object]]) -> None:
        self._items = items
        self.marked_read: list[str] = []

    def list_items(self) -> list[dict[str, object]]:
        return list(self._items)

    def mark_read(self, item_id: str) -> None:
        self.marked_read.append(item_id)
        for item in self._items:
            if str(item["id"]) == item_id:
                item["read"] = True


class TestNotificationCenterModel:
    """Verify notification center interaction behavior."""

    def test_open_and_close_toggle_visibility(self) -> None:
        model = NotificationCenterModel(_StoreStub([]))

        assert model.is_open is False
        model.open()
        assert model.is_open is True
        model.close()
        assert model.is_open is False

    def test_handle_key_navigates_marks_read_and_closes(self) -> None:
        store = _StoreStub(
            [
                {
                    "id": "n-1",
                    "severity": "info",
                    "source": "ext-a",
                    "text": "first",
                    "read": False,
                },
                {
                    "id": "n-2",
                    "severity": "warning",
                    "source": "ext-b",
                    "text": "second",
                    "read": False,
                },
            ]
        )
        model = NotificationCenterModel(store)

        assert model.handle_key("down") == ("noop", None)

        model.open()
        assert model.handle_key("down") == ("move", None)
        assert model.handle_key("enter") == ("read", "n-2")
        assert store.marked_read == ["n-2"]
        assert model.handle_key("escape") == ("close", None)
        assert model.is_open is False

    def test_render_lines_formats_entries_and_empty_state(self) -> None:
        populated = NotificationCenterModel(
            _StoreStub(
                [
                    {
                        "id": "n-1",
                        "severity": "warning",
                        "source": "ext-a",
                        "text": "check me",
                        "read": False,
                    },
                    {
                        "id": "n-2",
                        "severity": "info",
                        "source": "ext-b",
                        "text": "already read",
                        "read": True,
                    },
                ]
            )
        )
        empty = NotificationCenterModel(_StoreStub([]))

        lines = populated.render_lines()

        assert lines[0] == "*[WARNING] ext-a: check me"
        assert lines[1] == " [INFO] ext-b: already read"
        assert empty.render_lines() == ["[INFO] no notifications"]
