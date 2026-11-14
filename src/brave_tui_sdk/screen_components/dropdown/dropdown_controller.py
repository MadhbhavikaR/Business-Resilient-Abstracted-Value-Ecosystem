"""Controller wiring for dropdown component assets and behavior entrypoints."""

from pathlib import Path

from brave_tui_sdk.screen_components.dropdown.dropdown_model import DropdownComponentModel
from brave_tui_sdk.screen_components.dropdown.dropdown_service import DropdownComponentService


class DropdownComponentController:
    """Owns dropdown component assets and delegates logic to service."""

    def __init__(self) -> None:
        """Initialize the controller with a dropdown service instance."""
        self._service = DropdownComponentService()

    def root_path(self) -> Path:
        """Return the directory that contains the dropdown component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the dropdown BSML layout file.

        Returns:
            Path to ``dropdown.bsml`` inside the component directory.

        """
        return self.root_path() / "dropdown.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the dropdown TCSS stylesheet file.

        Returns:
            Path to ``dropdown.tcss`` inside the component directory.

        """
        return self.root_path() / "dropdown.tcss"

    def validated_options(self, options: list[str]) -> list[str]:
        """Validate and clean dropdown options through the service.

        Args:
            options: Raw option labels supplied by the caller.

        Returns:
            Option labels with surrounding whitespace removed and blank
            entries dropped.

        Raises:
            ValueError: If no non-blank option remains.

        """
        return self._service.validate_options(options)

    def model(self) -> DropdownComponentModel:
        """Return the default dropdown model from the service.

        Returns:
            A new ``DropdownComponentModel`` instance.

        """
        return self._service.model()
