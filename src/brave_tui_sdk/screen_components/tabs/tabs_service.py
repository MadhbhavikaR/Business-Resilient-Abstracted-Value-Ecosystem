"""Business service for tabs component."""

from __future__ import annotations

from brave_tui_sdk.screen_components.tabs.tabs_model import TabsComponentModel


class TabsComponentService:
    """Encapsulates tabs-specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the tabs component.

        Returns:
            The string ``"tabs"``.

        """
        return "tabs"

    @staticmethod
    def validate_tab_labels(labels: list[str]) -> list[str]:
        """Strip and filter tab labels.

        Args:
            labels: Raw tab labels.

        Returns:
            Non-blank tab labels with surrounding whitespace removed.

        Raises:
            ValueError: If no non-blank label remains.

        """
        cleaned = [label.strip() for label in labels if label.strip()]
        if not cleaned:
            raise ValueError("tabs component requires at least one tab label")
        return cleaned

    @staticmethod
    def model() -> TabsComponentModel:
        """Create a default tabs model.

        Returns:
            A new ``TabsComponentModel`` instance.

        """
        return TabsComponentModel()
