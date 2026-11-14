"""Business service for spinner component."""


class SpinnerComponentService:
    """Encapsulates spinner-specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the spinner component.

        Returns:
            The string ``"spinner"``.

        """
        return "spinner"
