"""Notification center browse/read model for overlay rendering."""

from __future__ import annotations

from brave_tui.tui_notifications.brave_tui_notifications import NotificationStore


class NotificationCenterModel:
    """Tracks selection and read-state actions over notifications."""

    def __init__(self, store: NotificationStore) -> None:
        self._store = store
        self._open = False
        self._index = 0

    def open(self) -> None:
        self._open = True

    def close(self) -> None:
        self._open = False

    @property
    def is_open(self) -> bool:
        return self._open

    def selected(self) -> dict[str, object] | None:
        items = self._store.list_items()
        if not items:
            return None
        self._index = max(0, min(self._index, len(items) - 1))
        return items[self._index]

    def handle_key(self, key: str) -> tuple[str, str | None]:
        if not self._open:
            return ("noop", None)
        items = self._store.list_items()
        action = "noop"
        item_id: str | None = None
        if key == "up" and items:
            self._index = max(0, self._index - 1)
            action = "move"
        elif key == "down" and items:
            self._index = min(len(items) - 1, self._index + 1)
            action = "move"
        elif key in {"enter", "return"}:
            selected = self.selected()
            if selected:
                item_id = str(selected["id"])
                self._store.mark_read(item_id)
                action = "read"
        elif key in {"escape", "esc"}:
            self.close()
            action = "close"
        return (action, item_id)

    def render_lines(self, limit: int = 8) -> list[str]:
        lines: list[str] = []
        for item in self._store.list_items()[: max(1, limit)]:
            mark = "*" if not bool(item["read"]) else " "
            prefix = str(item["severity"]).upper()
            lines.append(f"{mark}[{prefix}] {item['source']}: {item['text']}")
        if not lines:
            return ["[INFO] no notifications"]
        return lines
