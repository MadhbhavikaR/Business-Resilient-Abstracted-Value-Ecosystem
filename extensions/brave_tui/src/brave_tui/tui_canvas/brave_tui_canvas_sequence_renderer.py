"""Draws a parsed sequence diagram as text rows with one lane per participant."""

from __future__ import annotations

from rich.cells import cell_len
from rich.text import Text

from brave_tui.tui_canvas.brave_tui_canvas_glyphs import DOWN, LEFT, RIGHT, UP, CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_sequence_diagram import CanvasSequenceDiagram
from brave_tui.tui_canvas.brave_tui_canvas_sequence_event import CanvasSequenceEvent

_MIN_SPACING = 12
_SELF_WIDTH = 4


class CanvasSequenceRenderer:
    """Draw participants as boxes with lifelines, and events as rows between them.

    Each event starts on a new row, so the order of the source is kept. The
    lanes are spaced by the widest label, so every label fits between lanes.
    """

    def __init__(self, glyphs: CanvasGlyphs) -> None:
        """Store the glyph set.

        Args:
            glyphs: Unicode or ASCII characters for lines, arrows, and boxes.

        """
        self._glyphs = glyphs
        self._box = glyphs.box(rounded=False, heavy=False)

    def render(self, diagram: CanvasSequenceDiagram) -> tuple[Text, ...]:
        """Return the rows of the diagram, top to bottom.

        Args:
            diagram: Diagram from the sequence parser.

        Returns:
            Styled rows. Empty when the diagram has no participants.

        """
        return self.render_with_spans(diagram)[0]

    def render_with_spans(
        self, diagram: CanvasSequenceDiagram
    ) -> tuple[tuple[Text, ...], tuple[tuple[int, int], ...]]:
        """Return the rows, and the rows that each event uses.

        Args:
            diagram: Diagram from the sequence parser.

        Returns:
            The styled rows, and one ``(first_row, end_row)`` pair per event. The end row is exclusive.
            Both are empty when the diagram has no participants.

        """
        if not diagram.participants:
            return (), ()
        labels = {name: label.replace("\n", " ") for name, label in diagram.participants.items()}
        box_width = max(cell_len(label) for label in labels.values()) + 4
        widest_text = max((cell_len(event.text) for event in diagram.events), default=0)
        spacing = max(box_width, _MIN_SPACING, widest_text + 4)
        centers = {name: box_width // 2 + index * spacing for index, name in enumerate(labels)}

        rows: list[list[str]] = []
        self._header(rows, labels, centers, box_width)
        spans: list[tuple[int, int]] = []
        for event in diagram.events:
            rows.append(self._lane_row(centers))
            first = len(rows)
            self._event(rows, event, centers)
            spans.append((first, len(rows)))
        rows.append(self._lane_row(centers))
        self._header(rows, labels, centers, box_width)
        texts = tuple(Text("".join(row).rstrip()) for row in rows)
        return texts, tuple(spans)

    def _lane_row(self, centers: dict[str, int]) -> list[str]:
        """Return a row that holds only the lifelines."""
        row: list[str] = []
        for center in centers.values():
            self._put(row, center, self._glyphs.line(UP | DOWN, CanvasLineStyle.SOLID))
        return row

    def _header(
        self, rows: list[list[str]], labels: dict[str, str], centers: dict[str, int], width: int
    ) -> None:
        """Append the three rows of participant boxes."""
        top, middle, bottom = [], [], []
        h, v, tl, tr, bl, br = self._box
        for name, label in labels.items():
            left = centers[name] - width // 2
            inner = width - 2
            pad = inner - cell_len(label)
            self._write(top, left, tl + h * inner + tr)
            self._write(middle, left, v + " " * (pad // 2) + label + " " * (pad - pad // 2) + v)
            self._write(bottom, left, bl + h * inner + br)
        rows.extend([top, middle, bottom])

    def _event(self, rows: list[list[str]], event: CanvasSequenceEvent, centers: dict[str, int]) -> None:
        """Append the rows for one event."""
        if event.kind == "message":
            self._message(rows, event, centers)
        elif event.kind == "note":
            left = min(centers[name] for name in event.participants)
            row = self._lane_row(centers)
            self._write(row, left + 2, f"[ {event.text} ]")
            rows.append(row)
        else:
            row = self._lane_row(centers)
            self._write(row, 0, f"[{event.text}]")
            rows.append(row)

    def _message(self, rows: list[list[str]], event: CanvasSequenceEvent, centers: dict[str, int]) -> None:
        """Append the label row and the arrow row for one message."""
        source, target = (centers[name] for name in event.participants)
        if source == target:
            self._self_message(rows, event, centers, source)
            return
        if event.text:
            row = self._lane_row(centers)
            self._write(row, min(source, target) + 2, event.text)
            rows.append(row)
        row = self._lane_row(centers)
        line = self._glyphs.line(LEFT | RIGHT, event.style)
        for x in range(min(source, target) + 1, max(source, target)):
            self._put(row, x, line)
        if event.arrow:
            self._put(row, target, self._glyphs.arrow("right" if target > source else "left"))
        rows.append(row)

    def _self_message(
        self, rows: list[list[str]], event: CanvasSequenceEvent, centers: dict[str, int], center: int
    ) -> None:
        """Append the rows for a message from a lane to itself."""
        line = self._glyphs.line(LEFT | RIGHT, event.style)
        if event.text:
            row = self._lane_row(centers)
            self._write(row, center + 2, event.text)
            rows.append(row)
        top = self._lane_row(centers)
        self._put(top, center, self._glyphs.line(UP | DOWN | RIGHT, CanvasLineStyle.SOLID))
        for x in range(center + 1, center + _SELF_WIDTH):
            self._put(top, x, line)
        self._put(top, center + _SELF_WIDTH, self._glyphs.line(DOWN | LEFT, CanvasLineStyle.SOLID))
        rows.append(top)
        bottom = self._lane_row(centers)
        if event.arrow:
            self._put(bottom, center + 1, self._glyphs.arrow("left"))
        for x in range(center + 2, center + _SELF_WIDTH):
            self._put(bottom, x, line)
        self._put(bottom, center + _SELF_WIDTH, self._glyphs.line(UP | LEFT, CanvasLineStyle.SOLID))
        rows.append(bottom)

    @staticmethod
    def _put(row: list[str], x: int, char: str) -> None:
        """Set one cell, and pad the row with spaces up to that cell."""
        while len(row) <= x:
            row.append(" ")
        row[x] = char

    @classmethod
    def _write(cls, row: list[str], x: int, text: str) -> None:
        """Write text starting at one cell."""
        for offset, char in enumerate(text):
            cls._put(row, x + offset, char)
