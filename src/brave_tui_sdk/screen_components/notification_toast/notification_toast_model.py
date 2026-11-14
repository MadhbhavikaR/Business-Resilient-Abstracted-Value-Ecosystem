"""Model contract for notification_toast component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NotificationToastComponentModel:
    """Component model."""

    region: str = "notification_toast-region"
