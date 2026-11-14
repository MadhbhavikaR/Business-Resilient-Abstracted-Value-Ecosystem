"""Business service for status component."""


class StatusComponentService:
    """Encapsulates status-specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the status component.

        Returns:
            The string ``"status"``.

        """
        return "status"
