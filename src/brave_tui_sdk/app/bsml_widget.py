"""Embeddable BSML widget for workspace layouts and other Textual hosts."""

from __future__ import annotations

from textual.containers import Vertical
from textual.message import Message

from brave_tui_sdk.app.bsml_render_mixin import BsmlRenderMixin
from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.events.ui_event import UIEvent
from brave_tui_sdk.registry.component_registry import ComponentRegistry


class BsmlWidget(BsmlRenderMixin, Vertical):
    """Render BSML markup live inside any Textual container.

    Events raised by BSML elements are posted as `BsmlWidget.EventRaised`
    so the host can route them. Validation and feedback run inside the widget.
    """

    COMPONENTS = create_default_registry()
    DEFAULT_CSS = """
    .bsml-h1 { color: #ffb3c6; text-style: bold; margin: 0 0 1 0; border-bottom: heavy #ffb3c6; }
    .bsml-h2 { color: #bde0fe; text-style: bold; margin: 1 0 0 0; }
    .bsml-h3 { color: #cdb4db; text-style: bold underline; margin: 1 0 0 0; }
    .bsml-h4 { color: #ffd6a5; text-style: bold; margin: 1 0 0 0; }
    .bsml-h5 { color: #b5e48c; text-style: bold; margin: 1 0 0 0; }
    .bsml-h6 { color: #a9d6e5; text-style: italic; margin: 1 0 0 0; }
    """

    class EventRaised(Message):
        """A BSML element event, posted to the hosting widget tree."""

        def __init__(self, event: UIEvent) -> None:
            """Wrap a BSML element event for the host widget tree.

            Args:
                event: The UI event raised by a BSML element.

            """
            super().__init__()
            self.event = event

    def __init__(
        self,
        markup: str,
        *,
        registry: ComponentRegistry | None = None,
        widget_id: str | None = None,
        classes: str | None = None,
    ) -> None:
        """Create the widget and load its BSML markup.

        Args:
            markup: The BSML markup to render.
            registry: Optional component registry. The widget uses a copy of
                this registry. If omitted, the widget copies ``COMPONENTS``.
            widget_id: Optional Textual widget ID.
            classes: Optional space-separated CSS class names.

        """
        super().__init__(id=widget_id, classes=classes)
        self.registry = (registry or self.COMPONENTS).copy()
        self.event_handlers: dict[str, object] = {}
        self._load_bsml(markup)

    def on_mount(self) -> None:
        """Activate the rendered BSML elements after the widget mounts."""
        self._activate_bsml()

    def handle_event(self, event: UIEvent) -> None:
        """Post a UI event to the hosting widget tree as ``EventRaised``.

        Args:
            event: The UI event raised by a BSML element.

        """
        self.post_message(self.EventRaised(event))
