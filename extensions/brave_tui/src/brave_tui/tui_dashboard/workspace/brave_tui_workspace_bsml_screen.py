"""Host panel that renders a generic BSML workspace screen for an extension."""

from __future__ import annotations

from collections.abc import Callable

from textual import events
from textual.app import ComposeResult
from textual.widgets import Button, Input

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_bsml_template import (
    BraveTuiWorkspaceBsmlTemplate,
)
from brave_tui_sdk.app.bsml_widget import BsmlWidget
from brave_tui_sdk.workspace_activity_panel import WorkspaceActivityPanel

WorkspaceScreenCallback = Callable[[str, dict[str, object]], None]


class BraveTuiWorkspaceBsmlScreen(WorkspaceActivityPanel):
    """Show a BSML screen that an extension owns, and forward its events.

    The extension supplies the BSML template and the model. The host fills
    the template, mounts it, and maps key presses to button elements. The
    host calls ``on_event`` with ``closed`` once when the panel closes.
    """

    can_focus = True

    def __init__(
        self,
        screen_id: str,
        template: str,
        model: dict[str, object],
        on_event: WorkspaceScreenCallback,
        key_bindings: dict[str, str],
    ) -> None:
        """Create the panel without mounting its content.

        Args:
            screen_id: Textual ID for the panel.
            template: BSML text with ``${key}`` placeholders.
            model: Values for the placeholders.
            on_event: Callback that receives ``(element_id, payload)``.
            key_bindings: Map of key name to the BSML button element ID.

        """
        super().__init__(id=screen_id)
        self._template = template
        self._model = dict(model)
        self._on_event = on_event
        self._key_bindings = dict(key_bindings)
        self._body_revision = 0
        self._closed_reported = False

    def compose(self) -> ComposeResult:
        yield self._make_body()

    def update_model(self, model: dict[str, object]) -> None:
        """Replace the model and re-render the body.

        Args:
            model: The new placeholder values.

        """
        self._model = dict(model)
        old_body = self.query_one(BsmlWidget)
        typed_values = {widget.id: widget.value for widget in old_body.query(Input) if widget.id}
        old_body.remove()
        self._body_revision += 1
        self.mount(self._make_body())
        if typed_values:
            self.call_after_refresh(self._restore_typed_values, typed_values)

    def _restore_typed_values(self, typed_values: dict[str, str]) -> None:
        """Put back the text that the user typed before a re-render."""
        for input_id, value in typed_values.items():
            for widget in self.query(f"#{input_id}"):
                if isinstance(widget, Input):
                    widget.value = value

    def on_bsml_widget_event_raised(self, message: BsmlWidget.EventRaised) -> None:
        """Forward an element event to the extension callback."""
        event = message.event
        self._on_event(event.element_id or "", {"event": event.name, "value": event.value})
        message.stop()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Forward a button press to the extension callback, for keys and mouse."""
        self._on_event(event.button.id or "", {"event": "click", "value": None})
        event.stop()

    def on_key(self, event: events.Key) -> None:
        """Press the button mapped to the key. Typed text stays in a focused input."""
        if event.is_printable and isinstance(self.app.focused, Input):
            return
        element_id = self._key_bindings.get(event.key.lower())
        if element_id is None:
            return
        buttons = self.query(f"#{element_id}")
        if not buttons:
            return
        button = buttons.first()
        if isinstance(button, Button):
            button.press()
            event.stop()

    def on_mount(self) -> None:
        """Report ``ready`` after the body is drawn, so callers can bind its widgets."""
        self.call_after_refresh(self._on_event, "", {"event": "ready", "value": None})

    def on_unmount(self) -> None:
        """Report the close once, whatever closed the panel."""
        if self._closed_reported:
            return
        self._closed_reported = True
        self._on_event("", {"event": "closed", "value": None})

    def _make_body(self) -> BsmlWidget:
        markup = BraveTuiWorkspaceBsmlTemplate.render(self._template, self._model)
        return BsmlWidget(markup, widget_id=f"{self.id}-body-{self._body_revision}")
