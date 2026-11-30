"""Parsed Mermaid sequence diagram."""

from __future__ import annotations

from dataclasses import dataclass, field

from brave_tui.tui_canvas.brave_tui_canvas_sequence_event import CanvasSequenceEvent


@dataclass
class CanvasSequenceDiagram:
    """A sequence diagram with its participants and its ordered events.

    Attributes:
        source: The Mermaid text that produced the diagram.
        participants: Participant id to display label, in lane order.
        events: Messages, notes, and block dividers in source order.
        warnings: Non-fatal notices, such as ignored statements.

    """

    source: str
    participants: dict[str, str] = field(default_factory=dict)
    events: list[CanvasSequenceEvent] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def message_count(self) -> int:
        """Return the number of messages."""
        return sum(1 for event in self.events if event.kind == "message")
