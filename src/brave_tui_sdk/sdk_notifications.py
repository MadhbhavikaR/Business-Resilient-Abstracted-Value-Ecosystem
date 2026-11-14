"""SDK namespace for publishing and managing notifications."""

from __future__ import annotations


class TuiSdkNotifications:
    """Notification helper methods exposed to extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

    def push(
        self,
        severity: str,
        source: str,
        text: str,
        action_command: str | None = None,
    ) -> str:
        """Create a notification and return its unique id.

        Args:
            severity: One of ``info``, ``success``, ``warning``, ``error``.
            source: Extension/source label shown in the notifications page.
            text: Human-readable message body.
            action_command: Optional slash command to run from the notification.

        Returns:
            str: Notification id.

        """
        return self._runtime.push_notification(
            severity=severity,
            source=source,
            text=text,
            action_command=action_command,
        )

    def list(self) -> list[dict[str, object]]:
        """Return notifications sorted from newest to oldest."""
        return self._runtime.notifications.list_items()

    def mark_read(self, notification_id: str) -> bool:
        """Mark one notification as read.

        Returns:
            bool: ``True`` if the notification state changed.

        """
        changed = self._runtime.notifications.mark_read(notification_id)
        if changed:
            self._runtime.refresh_unread_count()
        return changed

    def mark_unread(self, notification_id: str) -> bool:
        """Mark one notification as unread.

        Returns:
            bool: ``True`` if the notification state changed.

        """
        changed = self._runtime.notifications.mark_unread(notification_id)
        if changed:
            self._runtime.refresh_unread_count()
        return changed
