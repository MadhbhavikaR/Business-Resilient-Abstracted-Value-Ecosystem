"""Common service for form_field component."""


class FormFieldComponentService:
    """Exposes component metadata."""

    def component_name(self) -> str:
        """Return the public name of the form-field component.

        Returns:
            The string ``"form_field"``.

        """
        return "form_field"
