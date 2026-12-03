"""Parser for render-only Mermaid timeline, gantt, and kanban subsets."""

from __future__ import annotations

import re

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText
from brave_tui.tui_canvas.brave_tui_canvas_text_diagram import CanvasTextDiagram

_HEADER_TYPES = frozenset({"timeline", "gantt", "kanban"})
_SECTION = re.compile(r"^section\s+(.+)$", re.IGNORECASE)
_TIMELINE_ITEM = re.compile(r"^(.+?)\s*:\s*(.+)$")
_GANTT_ITEM = re.compile(r"^(.+?)\s*:\s*(.+)$")
_GANTT_DIRECTIVE = re.compile(
    r"^(dateFormat|axisFormat|tickInterval|excludes|todayMarker|weekday)\b", re.IGNORECASE
)


class CanvasTextDiagramParser:
    """Parse a deliberately small, documented subset of timeline/gantt/kanban.

    These families have no graph topology in the current BRAVE model. Their
    source is normalized into semantic rows and rendered as text, not exposed
    as fake graph nodes.
    """

    def parse(self, source: str) -> CanvasTextDiagram:
        """Parse one render-only diagram and preserve unsupported syntax errors."""
        lines = source.splitlines()
        header_index = next(
            (index for index, raw in enumerate(lines) if raw.strip() and not raw.strip().startswith("%%")),
            None,
        )
        if header_index is None:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "the source is empty",
                fix="Start with 'timeline', 'gantt', or 'kanban'.",
            )
        diagram_type = lines[header_index].strip().casefold()
        if diagram_type not in _HEADER_TYPES:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "expected a render-only diagram header",
                line=header_index + 1,
                excerpt=lines[header_index].strip(),
                fix="Start with 'timeline', 'gantt', or 'kanban'.",
            )
        rows: list[tuple[str, str]] = []
        warnings: list[str] = []
        title = ""
        current_section = ""
        item_count = 0
        kanban_column_indent: int | None = None
        for number, raw in enumerate(lines[header_index + 1 :], start=header_index + 2):
            text = raw.strip()
            if not text or text.startswith("%%"):
                continue
            if text.casefold().startswith("title "):
                title = CanvasText.sanitize(text[6:])
                if title:
                    rows.append(("title", title))
                continue
            if diagram_type == "gantt" and _GANTT_DIRECTIVE.match(text):
                warnings.append(f"line {number}: {text.split(None, 1)[0]} is retained as metadata but not plotted")
                continue
            section = _SECTION.match(text)
            if section:
                current_section = CanvasText.sanitize(section.group(1))
                rows.append(("subgraph", current_section))
                if diagram_type == "kanban":
                    kanban_column_indent = len(raw) - len(raw.lstrip())
                continue
            if diagram_type == "timeline":
                match = _TIMELINE_ITEM.fullmatch(text)
                if match is None:
                    raise self._unsupported(number, text, diagram_type)
                date, event = (CanvasText.sanitize(part) for part in match.groups())
                rows.append(("label", f"  {date}  —  {event}"))
                item_count += 1
                continue
            if diagram_type == "gantt":
                match = _GANTT_ITEM.fullmatch(text)
                if match is None:
                    raise self._unsupported(number, text, diagram_type)
                task, schedule = (CanvasText.sanitize(part) for part in match.groups())
                rows.append(("label", f"  {task}  ·  {schedule}"))
                item_count += 1
                continue
            indent = len(raw) - len(raw.lstrip())
            if diagram_type == "kanban":
                if text.startswith("[") and text.endswith("]"):
                    if kanban_column_indent is None or indent <= kanban_column_indent:
                        raise self._unsupported(number, text, diagram_type)
                    card = CanvasText.sanitize(text[1:-1])
                    rows.append(("label", f"    • {card}"))
                    item_count += 1
                elif indent > 0 and not text.startswith("["):
                    current_section = CanvasText.sanitize(text)
                    rows.append(("subgraph", current_section))
                    kanban_column_indent = indent
                else:
                    raise self._unsupported(number, text, diagram_type)
                continue
            raise self._unsupported(number, text, diagram_type)
        if item_count == 0:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"{diagram_type} diagram contains no renderable items",
                fix="Add at least one event, task, or kanban card.",
            )
        return CanvasTextDiagram(
            diagram_type=diagram_type,
            rows=tuple(rows),
            item_count=item_count,
            source=source,
            warnings=tuple(warnings),
        )

    @staticmethod
    def _unsupported(line: int, text: str, diagram_type: str) -> CanvasError:
        return CanvasError(
            CanvasErrorCategory.UNSUPPORTED,
            f"{diagram_type} statement is outside BRAVE's supported render-only subset",
            line=line,
            excerpt=text,
            fix=(
                "Use section headings and simple event/task lines for timeline and gantt; "
                "use section headings with indented [Card] entries for kanban."
            ),
        )
