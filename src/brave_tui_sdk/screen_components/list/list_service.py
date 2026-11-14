"""Business service for list component."""


class ListComponentService:
    """Encapsulates list-specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the list component.

        Returns:
            The string ``"list"``.

        """
        return "list"
