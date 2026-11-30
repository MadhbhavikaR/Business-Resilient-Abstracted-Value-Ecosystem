"""Parser for Mermaid ``sequenceDiagram`` source into a ``CanvasSequenceDiagram``."""

from __future__ import annotations

import re

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_sequence_diagram import CanvasSequenceDiagram
from brave_tui.tui_canvas.brave_tui_canvas_sequence_event import CanvasSequenceEvent
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_HEADER = re.compile(r"^sequenceDiagram$")
_PARTICIPANT = re.compile(r"^(?:participant|actor)\s+(\w+)(?:\s+as\s+(.+))?$")
_MESSAGE = re.compile(r"^(\w+)\s*(-->>|->>|-->|->|--x|-x|--\)|-\))\s*(\w+)\s*(?::\s*(.*))?$")
_NOTE = re.compile(r"^note\s+(?:over|left of|right of)\s+(.+?)\s*:\s*(.*)$", re.IGNORECASE)
_BLOCK = re.compile(r"^(loop|alt|opt|par|critical|break|rect|else|and|option)\b\s*(.*)$")
_IGNORED = re.compile(
    r"^(autonumber|activate|deactivate|title|box|link|links|properties|details|create|destroy)\b"
)
_OPERATORS: dict[str, tuple[CanvasLineStyle, bool]] = {
    "->>": (CanvasLineStyle.SOLID, True),
    "-->>": (CanvasLineStyle.DOTTED, True),
    "->": (CanvasLineStyle.SOLID, False),
    "-->": (CanvasLineStyle.DOTTED, False),
    "-x": (CanvasLineStyle.SOLID, True),
    "--x": (CanvasLineStyle.DOTTED, True),
    "-)": (CanvasLineStyle.SOLID, True),
    "--)": (CanvasLineStyle.DOTTED, True),
}
_FIX = (
    "Write one statement for each line, for example 'Alice->>Bob: Hello', "
    "'participant Alice as A', or 'Note over Alice,Bob: text'."
)


class CanvasSequenceParser:
    """Parse Mermaid ``sequenceDiagram`` source.

    Participants keep the order of their first mention, or their ``participant``
    line. Statements that only affect the Mermaid renderer, such as
    ``activate``, produce a warning and are skipped.
    """

    @staticmethod
    def accepts(header: str) -> bool:
        """Return True when a header line starts a sequence diagram."""
        return _HEADER.match(header) is not None

    def parse(self, source: str) -> CanvasSequenceDiagram:
        """Return the diagram that ``source`` describes.

        Args:
            source: Mermaid sequence diagram text.

        Raises:
            CanvasError: The source has a syntax error or no header line.

        """
        diagram = CanvasSequenceDiagram(source=source)
        statements = [
            (number, raw.strip())
            for number, raw in enumerate(source.splitlines(), start=1)
            if raw.strip() and not raw.strip().startswith("%%")
        ]
        if not statements or not self.accepts(statements[0][1]):
            line = statements[0][0] if statements else None
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "expected a sequenceDiagram header",
                line=line,
                fix="Start the source with 'sequenceDiagram'.",
            )
        for line, text in statements[1:]:
            self._statement(diagram, text, line)
        return diagram

    def _statement(self, diagram: CanvasSequenceDiagram, text: str, line: int) -> None:
        """Apply one statement to the diagram."""
        if text == "end":
            return
        participant = _PARTICIPANT.match(text)
        if participant:
            self._declare(diagram, participant.group(1), participant.group(2))
            return
        message = _MESSAGE.match(text)
        if message:
            self._message(diagram, message, line)
            return
        note = _NOTE.match(text)
        if note:
            names = tuple(name.strip() for name in note.group(1).split(","))
            for name in names:
                self._declare(diagram, name)
            diagram.events.append(
                CanvasSequenceEvent(
                    kind="note",
                    participants=names,
                    text=CanvasText.sanitize(note.group(2)),
                    line=line,
                )
            )
            return
        block = _BLOCK.match(text)
        if block:
            title = " ".join(part for part in (block.group(1), CanvasText.sanitize(block.group(2))) if part)
            diagram.events.append(CanvasSequenceEvent(kind="block", participants=(), text=title, line=line))
            return
        ignored = _IGNORED.match(text)
        if ignored:
            diagram.warnings.append(f"line {line}: '{ignored.group(1)}' is ignored by the text renderer.")
            return
        raise CanvasError(
            CanvasErrorCategory.PARSE,
            "unexpected text in sequence diagram statement",
            line=line,
            excerpt=text,
            fix=_FIX,
        )

    @staticmethod
    def _declare(diagram: CanvasSequenceDiagram, name: str, alias: str | None = None) -> None:
        """Add a participant, or set its label when an alias is given."""
        if alias is not None:
            diagram.participants[name] = CanvasText.sanitize(alias).replace("\n", " ")
        else:
            diagram.participants.setdefault(name, name)

    def _message(self, diagram: CanvasSequenceDiagram, match: re.Match[str], line: int) -> None:
        """Add the participants and the message for one arrow statement."""
        sender, operator, receiver, label = match.groups()
        self._declare(diagram, sender)
        self._declare(diagram, receiver)
        style, arrow = _OPERATORS[operator]
        diagram.events.append(
            CanvasSequenceEvent(
                kind="message",
                participants=(sender, receiver),
                text=CanvasText.sanitize(label or ""),
                style=style,
                arrow=arrow,
                line=line,
            )
        )
