"""Clickable label widget that focuses its associated control."""

from __future__ import annotations

from typing import TYPE_CHECKING

from textual.events import Click
from textual.widgets import Static

if TYPE_CHECKING:
    from brave_tui_sdk.app.brave_app import BraveApp


class LabelWidget(Static):
    """Render a label and focus its target when clicked, like an HTML label."""

    def __init__(self, text: str, target_id: str | None, app: BraveApp) -> None:
        """Create the label and store the control it focuses.

        Args:
            text: The label text.
            target_id: The ``id`` of the control to focus on click, or ``None``
                for a label with no target.
            app: The app whose ``widget_by_id`` map finds the target.

        """
        super().__init__(text)
        self._target_id = target_id
        self._brave_app = app

    def on_click(self, event: Click) -> None:
        """Focus the target control when the label is clicked.

        Args:
            event: The click event. Its details are not used.

        """
        del event
        if self._target_id is None:
            return
        target = self._brave_app.widget_by_id.get(self._target_id)
        if target is not None and target.can_focus:
            target.focus()
