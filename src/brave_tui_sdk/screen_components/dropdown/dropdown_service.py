"""Business service for dropdown component."""

from __future__ import annotations

from brave_tui_sdk.screen_components.dropdown.dropdown_model import DropdownComponentModel


class DropdownComponentService:
    """Encapsulates dropdown-specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the dropdown component.

        Returns:
            The string ``"dropdown"``.

        """
        return "dropdown"

    @staticmethod
    def validate_options(options: list[str]) -> list[str]:
        """Strip and filter dropdown option labels.

        Args:
            options: Raw option labels.

        Returns:
            Non-blank option labels with surrounding whitespace removed.

        Raises:
            ValueError: If no non-blank option remains.

        """
        cleaned = [option.strip() for option in options if option.strip()]
        if not cleaned:
            raise ValueError("dropdown component requires at least one option")
        return cleaned

    @staticmethod
    def model() -> DropdownComponentModel:
        """Create a default dropdown model.

        Returns:
            A new ``DropdownComponentModel`` instance.

        """
        return DropdownComponentModel()
