"""Common service for text_box component."""

from brave_tui_sdk.screen_components.text_box.text_box_model import TextBoxComponentModel
from brave_tui_sdk.screen_components.text_box.text_box_widget import TextBoxInputWidget


class TextBoxComponentService:
    """Builds reusable text_box widgets and metadata."""

    def component_name(self) -> str:
        """Return the public name of the text-box component.

        Returns:
            The string ``"text_box"``.

        """
        return "text_box"

    @staticmethod
    def build_input(model: TextBoxComponentModel) -> TextBoxInputWidget:
        """Build one reusable text-box input widget from component model."""
        return TextBoxInputWidget(model)
