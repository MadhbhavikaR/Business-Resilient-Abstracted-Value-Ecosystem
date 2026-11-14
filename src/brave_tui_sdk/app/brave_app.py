"""Public Textual application adapter."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from textual.app import App
from textual.css.query import NoMatches
from textual.widgets import Button, Checkbox, Input, Static, TextArea

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.app.bsml_render_mixin import BsmlRenderMixin
from brave_tui_sdk.events.ui_event import UIEvent
from brave_tui_sdk.registry.component_registry import ComponentRegistry

EventHandler = Callable[[UIEvent], None]
BASE_CSS = """
Screen { overflow-y: auto; }
.bsml-field-feedback { margin: 0 0 1 0; }
.bsml-field-feedback-error { color: #ff6b6b; }
.bsml-field-feedback-warning { color: #ffd166; }
.bsml-field-feedback-suggestion { color: #7bd88f; }
"""


class BraveApp(BsmlRenderMixin, App[None]):
    """Build an interactive Textual application from markup and Textual CSS."""

    markup = "<p>BRAVE TUI SDK</p>"
    css = ""
    TITLE = "BRAVE TUI"
    CSS = BASE_CSS
    COMPONENTS = create_default_registry()

    def __init__(
        self,
        *,
        event_handlers: Mapping[str, EventHandler] | None = None,
        registry: ComponentRegistry | None = None,
        **kwargs: object,
    ) -> None:
        """Create the app and load its BSML markup.

        Args:
            event_handlers: Optional mapping from event names to handler callables.
                Copied into a new dict so later changes to the input do not
                affect the app.
            registry: Optional component registry. The app uses a copy of this
                registry. If omitted, the app copies ``COMPONENTS``.
            **kwargs: Extra keyword arguments passed to ``textual.app.App``.

        """
        super().__init__(**kwargs)
        self.registry = (registry or self.COMPONENTS).copy()
        self.event_handlers = dict(event_handlers or {})
        self._load_bsml(self.markup)
        self.CSS = f"{BASE_CSS}\n{self.css}"

    def on_mount(self) -> None:
        """Activate the rendered BSML elements after the app mounts."""
        self._activate_bsml()

    def handle_event(self, event: UIEvent) -> None:
        """Ignore a UI event. Subclasses override this to handle events.

        Args:
            event: The UI event raised by a BSML element.

        """
        del event

    def set_text(self, element_id: str, value: str) -> None:
        """Set the text of a rendered element.

        The update method depends on the widget type. ``Static`` uses
        ``update``. ``Input`` and ``TextArea`` set their text value. ``Button``
        and ``Checkbox`` set their label.

        Args:
            element_id: The ``id`` of the rendered element to update.
            value: The new text.

        Raises:
            TypeError: If ``value`` is not a string.
            KeyError: If no rendered element has ``element_id``.
            ValueError: If the element type does not support text updates.

        """
        if not isinstance(value, str):
            raise TypeError("value must be a string")
        widget = self.widget_by_id.get(element_id)
        if widget is None:
            raise KeyError(f"No rendered element with id {element_id!r}.")
        if isinstance(widget, Static):
            widget.update(value)
        elif isinstance(widget, Input):
            widget.value = value
        elif isinstance(widget, TextArea):
            widget.text = value
        elif isinstance(widget, Button):
            widget.label = value
        elif isinstance(widget, Checkbox):
            widget.label = value
        else:
            raise ValueError(f"Element {element_id!r} does not support text updates.")

    def set_footer_message(self, text: str) -> None:
        """Set the footer message for host shells embedding this app.

        Does nothing if the app is not mounted or has no ``#footer`` element.

        Args:
            text: The message to show in the footer.

        """
        if self.is_mounted:
            try:
                self.query_one("#footer").update(str(text))
            except NoMatches:
                pass
