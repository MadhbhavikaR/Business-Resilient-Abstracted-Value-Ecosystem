"""Common service for badge component."""


class BadgeComponentService:
    """Exposes component metadata."""

    def component_name(self) -> str:
        """Return the public name of the badge component.

        Returns:
            The string ``"badge"``.

        """
        return "badge"
