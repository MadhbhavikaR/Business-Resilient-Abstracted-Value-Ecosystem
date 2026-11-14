"""Common service for notification_toast component."""


class NotificationToastComponentService:
    """Exposes component metadata."""

    def component_name(self) -> str:
        """Return the public name of the notification-toast component.

        Returns:
            The string ``"notification_toast"``.

        """
        return "notification_toast"
