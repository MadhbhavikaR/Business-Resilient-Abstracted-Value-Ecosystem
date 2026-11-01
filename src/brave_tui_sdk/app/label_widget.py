"""Clickable label widget that focuses its associated control."""

from textual.events import Click
from textual.widgets import Static


class LabelWidget(Static):
    """Render a label and focus its target when clicked, like an HTML label."""

    def __init__(self, text: str, target_id: str | None, app) -> None:
        super().__init__(text)
        self._target_id = target_id
        self._brave_app = app

    def on_click(self, event: Click) -> None:
        del event
        if self._target_id is None:
            return
        target = self._brave_app._widget_by_id.get(self._target_id)
        if target is not None and target.can_focus:
            target.focus()
