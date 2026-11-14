"""Business service for alert component."""


class AlertComponentService:
    """Encapsulates alert-specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the alert component.

        Returns:
            The string ``"alert"``.

        """
        return "alert"
