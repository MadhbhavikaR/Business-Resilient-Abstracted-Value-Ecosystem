"""Common service for table component."""


class TableComponentService:
    """Exposes component metadata."""

    def component_name(self) -> str:
        """Return the public name of the table component.

        Returns:
            The string ``"table"``.

        """
        return "table"
