"""Common service for accordion component."""


class AccordionComponentService:
    """Exposes component metadata."""

    def component_name(self) -> str:
        """Return the public name of the accordion component.

        Returns:
            The string ``"accordion"``.

        """
        return "accordion"
