"""Controller wiring for notification_toast component assets."""

from pathlib import Path


class NotificationToastComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the notification-toast component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the notification-toast BSML layout file.

        Returns:
            Path to ``notification_toast.bsml`` inside the component directory.

        """
        return self.root_path() / "notification_toast.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the notification-toast TCSS stylesheet file.

        Returns:
            Path to ``notification_toast.tcss`` inside the component directory.

        """
        return self.root_path() / "notification_toast.tcss"
