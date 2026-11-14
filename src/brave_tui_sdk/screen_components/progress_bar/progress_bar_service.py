"""Common service for progress_bar component."""


class ProgressBarComponentService:
    """Exposes component metadata."""

    def component_name(self) -> str:
        """Return the public name of the progress-bar component.

        Returns:
            The string ``"progress_bar"``.

        """
        return "progress_bar"
