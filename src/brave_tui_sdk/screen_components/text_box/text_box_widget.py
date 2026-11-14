"""Reusable Input widget backed by text_box component contracts."""

from textual.widgets import Input

from brave_tui_sdk.screen_components.text_box.text_box_model import TextBoxComponentModel


class TextBoxInputWidget(Input):
    """Input widget configured from ``TextBoxComponentModel``."""

    def __init__(self, model: TextBoxComponentModel) -> None:
        """Create the input widget from a text-box model.

        Args:
            model: Text-box settings that supply the initial value, placeholder,
                id, disabled flag, and name.

        """
        super().__init__(
            value=model.value,
            placeholder=model.placeholder,
            id=model.input_id,
            disabled=model.disabled,
            name=model.name,
        )
        self._model = model

    @property
    def model(self) -> TextBoxComponentModel:
        """Return immutable text-box model used for this widget."""
        return self._model
