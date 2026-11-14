"""Business service for sparkline component."""


class SparklineComponentService:
    """Encapsulates sparkline-specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the sparkline component.

        Returns:
            The string ``"sparkline"``.

        """
        return "sparkline"
