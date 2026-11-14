"""Click handlers that make the generic component samples interactive."""

from __future__ import annotations

from typing import Any

from brave_tui_sdk.events.ui_event import UIEvent


class SampleInteractionHandler:
    """Update sample widgets when their ``onclick`` bindings fire.

    Status, badge, and toast samples cycle through their states on each
    click. The button sample toggles a message line below it. Each handler
    finds its target by widget id in the host app, so the same handler works
    for the baseline and variant samples.
    """

    CYCLES: dict[str, tuple[str, ...]] = {
        "sample.status": ("✔ Ready", "⟳ Busy", "✖ Failed"),
        "sample.badge": ("New", "Updated", "Archived"),
        "sample.toast": ("Saved", "Syncing…", "Synced"),
    }
    BUTTON_EVENT = "sample.button"
    PALETTE_EVENT = "sample.palette"
    BUTTON_MESSAGES: tuple[str, str] = (
        "Press Run to show the message.",
        "Message shown. Press Run to hide it.",
    )

    def __init__(self, app: object) -> None:
        """Store the host app used to find sample widgets.

        Args:
            app: The host app that exposes ``query_one`` for its samples.

        """
        self._app = app
        self._state: dict[str, int] = {}

    def handlers(self) -> dict[str, object]:
        """Return the event-name to handler mapping for a BSML widget.

        Returns:
            A mapping that can be assigned to ``BsmlWidget.event_handlers``.

        """
        names = (*self.CYCLES, self.BUTTON_EVENT, self.PALETTE_EVENT)
        return {name: self for name in names}

    def __call__(self, event: UIEvent) -> None:
        """Handle one click event from a sample.

        Args:
            event: The UI event raised by the clicked sample element.

        """
        element_id = event.element_id or ""
        if not element_id:
            return
        if event.name == self.BUTTON_EVENT:
            self._toggle_message(element_id)
            return
        if event.name == self.PALETTE_EVENT:
            self._show_palette_choice(element_id, event.value or "")
            return
        states = self.CYCLES.get(event.name)
        if states is None:
            return
        index = (self._state.get(element_id, 0) + 1) % len(states)
        self._state[element_id] = index
        self._target(element_id).update(states[index])

    def _toggle_message(self, button_id: str) -> None:
        key = f"message:{button_id}"
        index = (self._state.get(key, 0) + 1) % len(self.BUTTON_MESSAGES)
        self._state[key] = index
        self._target(f"{button_id}-message").update(self.BUTTON_MESSAGES[index])

    def _show_palette_choice(self, palette_id: str, choice: str) -> None:
        self._target(f"{palette_id}-message").update(f"Selected command: {choice}")

    def _target(self, element_id: str) -> Any:
        return self._app.query_one(f"#{element_id}")
