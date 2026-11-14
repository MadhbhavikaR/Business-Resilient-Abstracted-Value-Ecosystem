"""Business service for log-viewer component."""


class LogViewerComponentService:
    """Encapsulates log-viewer specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the log-viewer component.

        Returns:
            The string ``"log-viewer"``.

        """
        return "log-viewer"
