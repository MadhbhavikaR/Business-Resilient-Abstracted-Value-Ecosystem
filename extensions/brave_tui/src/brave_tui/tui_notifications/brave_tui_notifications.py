"""Notification store with unread tracking."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4
from brave_tui.tui_dashboard.brave_tui_screen_contract_service import required_screen_text


class NotificationStore:
    """Stores runtime and extension notifications with unread state."""

    def __init__(self) -> None:
        self._items: list[dict[str, object]] = []
        self._valid_severities = self._set_setting("notification-store-valid-severities")
        self._unknown_source = required_screen_text("notification-store-source-unknown")
        self._empty_text = required_screen_text("notification-store-text-empty")

    def add(
        self,
        severity: str,
        source: str,
        text: str,
        action_command: str | None = None,
        created_at_epoch: float | None = None,
    ) -> str:
        normalized = severity.strip().lower()
        if normalized not in self._valid_severities:
            raise ValueError(f"invalid notification severity: {severity}")

        now = datetime.now(timezone.utc)
        epoch = float(created_at_epoch) if created_at_epoch is not None else now.timestamp()
        action = (action_command or "").strip()

        item_id = str(uuid4())
        self._items.append(
            {
                "id": item_id,
                "severity": normalized,
                "source": source.strip() or self._unknown_source,
                "text": text.strip() or self._empty_text,
                "read": False,
                "action_command": action,
                "created_at_epoch": epoch,
                "created_at": datetime.fromtimestamp(epoch, tz=timezone.utc)
                .isoformat()
                .replace("+00:00", "Z"),
            }
        )
        return item_id

    def unread_count(self) -> int:
        return sum(1 for item in self._items if not bool(item["read"]))

    def list_items(self) -> list[dict[str, object]]:
        ordered = sorted(
            self._items,
            key=lambda item: float(item.get("created_at_epoch", 0.0) or 0.0),
            reverse=True,
        )
        return [dict(item) for item in ordered]

    def mark_read(self, notification_id: str) -> bool:
        return self.set_read(notification_id, True)

    def mark_unread(self, notification_id: str) -> bool:
        return self.set_read(notification_id, False)

    def set_read(self, notification_id: str, read: bool) -> bool:
        for item in self._items:
            if str(item["id"]) == notification_id:
                item["read"] = bool(read)
                return True
        return False

    def mark_all_read(self) -> int:
        changed = 0
        for item in self._items:
            if not bool(item["read"]):
                item["read"] = True
                changed += 1
        return changed

    @staticmethod
    def _set_setting(element_id: str) -> set[str]:
        values = [item.strip().lower() for item in required_screen_text(element_id).split(",")]
        return {value for value in values if value}
