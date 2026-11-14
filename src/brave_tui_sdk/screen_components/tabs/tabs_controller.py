"""Controller wiring for tabs component assets and behavior entrypoints."""

from pathlib import Path

from brave_tui_sdk.screen_components.tabs.tabs_model import TabsComponentModel
from brave_tui_sdk.screen_components.tabs.tabs_service import TabsComponentService


class TabsComponentController:
    """Owns tabs component assets and delegates logic to service."""

    def __init__(self) -> None:
        """Initialize the controller with a tabs service instance."""
        self._service = TabsComponentService()

    def root_path(self) -> Path:
        """Return the directory that contains the tabs component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the tabs BSML layout file.

        Returns:
            Path to ``tabs.bsml`` inside the component directory.

        """
        return self.root_path() / "tabs.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the tabs TCSS stylesheet file.

        Returns:
            Path to ``tabs.tcss`` inside the component directory.

        """
        return self.root_path() / "tabs.tcss"

    def validated_labels(self, labels: list[str]) -> list[str]:
        """Validate and clean tab labels through the service.

        Args:
            labels: Raw tab labels supplied by the caller.

        Returns:
            Tab labels with surrounding whitespace removed and blank entries
            dropped.

        Raises:
            ValueError: If no non-blank label remains.

        """
        return self._service.validate_tab_labels(labels)

    def model(self) -> TabsComponentModel:
        """Return the default tabs model from the service.

        Returns:
            A new ``TabsComponentModel`` instance.

        """
        return self._service.model()
