"""One ordered row of a parsed sequence diagram."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle


@dataclass(frozen=True)
class CanvasSequenceEvent:
    """A message, a note, or a block divider, in source order.

    Attributes:
        kind: ``message`` for an arrow, ``note`` for a note, or ``block`` for a
            ``loop``, ``alt``, or similar divider.
        participants: Participant ids the event touches. A message lists the
            sender then the receiver. A note lists the lanes it spans.
        text: Label, note text, or block title. Empty when there is none.
        style: Stroke style of a message.
        arrow: True when a message ends in an arrowhead.
        line: One-based source line.

    """

    kind: Literal["message", "note", "block"]
    participants: tuple[str, ...]
    text: str = ""
    style: CanvasLineStyle = CanvasLineStyle.SOLID
    arrow: bool = True
    line: int | None = None
