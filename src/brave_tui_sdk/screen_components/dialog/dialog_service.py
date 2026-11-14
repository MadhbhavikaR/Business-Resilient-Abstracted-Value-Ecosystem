"""Business service for dialog component."""


class DialogComponentService:
    """Encapsulates dialog-specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the dialog component.

        Returns:
            The string ``"dialog"``.

        """
        return "dialog"
