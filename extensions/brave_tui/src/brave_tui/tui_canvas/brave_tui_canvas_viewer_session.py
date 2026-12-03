"""Selection, zoom, and search state for the canvas viewer. It holds no Textual objects."""

from __future__ import annotations

from rich.text import Text

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_detail_provider import (
    DiagramCanvasDetailProvider,
)
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_navigator import DiagramCanvasNavigator
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_region import DiagramCanvasRegion

from brave_tui.tui_canvas.brave_tui_canvas_arrow_style import CanvasArrowStyle
from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_glyphs import CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_scene import CanvasScene
from brave_tui.tui_canvas.brave_tui_canvas_sequence_diagram import CanvasSequenceDiagram
from brave_tui.tui_canvas.brave_tui_canvas_sequence_renderer import CanvasSequenceRenderer
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText
from brave_tui.tui_canvas.brave_tui_canvas_theme import CanvasTheme

_START_DETAIL = CanvasDetailLevel.NORMAL
_EVENT_PREFIX = "event-"
NavigationFrame = tuple[
    CanvasDiagram | CanvasSequenceDiagram,
    CanvasDetailLevel,
    CanvasDetailLevel,
    str | None,
    str,
    str,
    tuple[tuple[str, str], ...],
    dict[CanvasDetailLevel, CanvasScene],
    tuple[tuple[Text, ...], tuple[tuple[int, int], ...]] | None,
    tuple[int, int],
]


def _event_key(index: int) -> str:
    """Return the region id of the sequence event at the index."""
    return f"{_EVENT_PREFIX}{index}"


def _event_index(key: str) -> int:
    """Return the event index for a region id such as ``event-2``."""
    return int(key.removeprefix(_EVENT_PREFIX))


class CanvasViewerSession:
    """Hold the parsed diagram, the current detail level, and the selected node or event.

    A sequence diagram has no detail levels. Each event is a selectable item,
    with the id ``event-<index>``, so the same keys work on both kinds.
    """

    def __init__(
        self,
        service: CanvasService,
        diagram: CanvasDiagram | CanvasSequenceDiagram,
        options: CanvasRenderOptions,
        detail: CanvasDetailLevel | None = None,
        detail_provider: DiagramCanvasDetailProvider | None = None,
    ) -> None:
        """Store the diagram and start at one detail level.

        Args:
            service: Lays out and draws the diagram.
            diagram: Parsed diagram from ``CanvasService.parse``.
            options: Render settings for the theme and glyphs.
            detail: Starting detail level. ``None`` starts at the normal level. A sequence diagram ignores it.
        """
        self._service = service
        self._diagram = diagram
        self._options = options
        self._start = detail or _START_DETAIL
        self._detail = self._start
        self._scenes: dict[CanvasDetailLevel, CanvasScene] = {}
        self._selected: str | None = None
        self._sequence_layout: tuple[tuple[Text, ...], tuple[tuple[int, int], ...]] | None = None
        self._detail_provider = detail_provider
        self._context_id = "root"
        self._title = "Diagram"
        self._detail_fields: tuple[tuple[str, str], ...] = ()
        self._navigation: list[NavigationFrame] = []
        self._restored_viewport = (0, 0)

    @property
    def context_id(self) -> str:
        """Return the id of the current provider context."""
        return self._context_id

    @property
    def can_go_back(self) -> bool:
        """Return True when the navigation stack has a parent context."""
        return bool(self._navigation)

    @property
    def breadcrumbs(self) -> tuple[str, ...]:
        """Return the titles from the root diagram to the current context."""
        return tuple(frame[5] for frame in self._navigation) + (self._title,)

    @property
    def restored_viewport(self) -> tuple[int, int]:
        """Return the parent viewport saved before the last drill-down."""
        return self._restored_viewport

    def activate(self, viewport: tuple[int, int] = (0, 0)) -> bool:
        """Resolve the selected item and open its child diagram or inspector details."""
        if self._detail_provider is None or self._selected is None:
            return False
        if isinstance(self._diagram, CanvasSequenceDiagram):
            label = self._diagram.events[_event_index(self._selected)].text
        else:
            label = self._diagram.nodes[self._selected].label
        detail = self._detail_provider.resolve(self._context_id, self._selected, label)
        if detail is None:
            return False
        child_diagram = None
        child_detail = None
        if detail.source is not None:
            child_diagram = self._service.parse(detail.source, self._options)
            child_detail = self._service.render(detail.source, self._options).detail
        self._navigation.append(
            (
                self._diagram,
                self._start,
                self._detail,
                self._selected,
                self._context_id,
                self._title,
                self._detail_fields,
                self._scenes,
                self._sequence_layout,
                viewport,
            )
        )
        if child_diagram is not None and child_detail is not None:
            self._diagram = child_diagram
            self._start = child_detail
            self._detail = child_detail
            self._selected = None
            self._scenes = {}
            self._sequence_layout = None
        self._context_id = detail.context_id
        self._title = CanvasText.sanitize(detail.title) or "Details"
        self._detail_fields = tuple(
            (
                CanvasText.sanitize(key),
                "[redacted]" if CanvasViewerSession._is_sensitive_key(key) else CanvasText.sanitize(value),
            )
            for key, value in detail.fields
        )
        if detail.source is not None:
            self.next_node()
        return True

    def back(self) -> bool:
        """Restore the previous diagram, selection, detail level, and viewport."""
        if not self._navigation:
            return False
        (
            self._diagram,
            self._start,
            self._detail,
            self._selected,
            self._context_id,
            self._title,
            self._detail_fields,
            self._scenes,
            self._sequence_layout,
            self._restored_viewport,
        ) = self._navigation.pop()
        return True

    @property
    def detail(self) -> CanvasDetailLevel:
        """Return the current detail level."""
        return self._detail

    @property
    def selected(self) -> str | None:
        """Return the id of the selected node, or None."""
        return self._selected

    @property
    def scene(self) -> CanvasScene:
        """Return the layout at the current detail level. It is built once per level."""
        if self._detail not in self._scenes:
            self._scenes[self._detail] = self._service.scene_for_fit(
                self._diagram, self._options, self._detail
            )
        return self._scenes[self._detail]

    @property
    def regions(self) -> dict[str, DiagramCanvasRegion]:
        """Return the clickable region of every node, or of every event in a sequence diagram."""
        if isinstance(self._diagram, CanvasSequenceDiagram):
            rows, spans = self._sequence()
            width = max((row.cell_len for row in rows), default=1)
            return {
                _event_key(index): DiagramCanvasRegion(_event_key(index), 0, first, width, end - first)
                for index, (first, end) in enumerate(spans)
            }
        return {
            node_id: DiagramCanvasRegion(node_id, box.x, box.y, box.width, box.height)
            for node_id, box in self.scene.layout.nodes.items()
        }

    def lines(self, selected_visible: bool = True) -> list[Text]:
        """Return the rows with the selection highlighted, or without it.

        Args:
            selected_visible: False draws the rows with no selection. The viewer uses it to blink.
        """
        if isinstance(self._diagram, CanvasSequenceDiagram):
            rows, spans = self._sequence()
            lines = [row.copy() for row in rows]
            if selected_visible and self._selected is not None:
                first, end = spans[_event_index(self._selected)]
                for row in lines[first:end]:
                    row.stylize("reverse")
            return lines
        selected = self._selected if selected_visible else None
        return list(self.scene.draw(selected).lines)

    def select(self, node_id: str) -> None:
        """Select one node, or one event in a sequence diagram.

        Args:
            node_id: Id of a node in the diagram, or ``event-<index>`` for a sequence event.

        Raises:
            ValueError: The node id is not in the diagram.
        """
        if isinstance(self._diagram, CanvasSequenceDiagram):
            if node_id not in self.regions:
                raise ValueError(f"Event {node_id!r} is not in the diagram. fix: pass an id such as event-0.")
        elif node_id not in self._diagram.nodes:
            raise ValueError(f"Node {node_id!r} is not in the diagram. fix: pass a node id from the diagram.")
        self._selected = node_id

    def next_node(self) -> None:
        """Select the next node in reading order. The last node wraps to the first."""
        order = DiagramCanvasNavigator.reading_order(self.regions)
        if not order:
            return
        if self._selected not in order:
            self._selected = order[0]
            return
        self._selected = order[(order.index(self._selected) + 1) % len(order)]

    def zoom(self, delta: int) -> None:
        """Change the detail level. The selection stays.

        Levels that exceed the width or height limit are skipped.

        Args:
            delta: Positive zooms in (more detail). Negative zooms out.
        """
        candidate = self._detail
        while True:
            stepped = candidate.step(delta)
            if stepped is candidate:
                return
            candidate = stepped
            if self._level_fits(candidate):
                self._detail = candidate
                return

    def _level_fits(self, detail: CanvasDetailLevel) -> bool:
        if isinstance(self._diagram, CanvasSequenceDiagram):
            return True
        result = self._service.scene_for_fit(self._diagram, self._options, detail).draw()
        return CanvasService.fits(result, self._options)

    def reset_zoom(self) -> None:
        """Return to the detail level that the viewer started with."""
        self._detail = self._start

    def search(self, text: str) -> bool:
        """Select the first node whose id or label contains the text. Case does not matter.

        Args:
            text: Text to find. Empty text finds nothing.

        Returns:
            True when a node matched.
        """
        needle = text.strip().lower()
        if not needle:
            return False
        if isinstance(self._diagram, CanvasSequenceDiagram):
            return self._search_sequence(self._diagram, needle)
        for node in self._diagram.nodes.values():
            if needle in node.node_id.lower() or needle in node.label.lower():
                self._selected = node.node_id
                return True
        return False

    def _search_sequence(self, diagram: CanvasSequenceDiagram, needle: str) -> bool:
        """Select the first event that has the text, or that names a matching participant."""
        for index, event in enumerate(diagram.events):
            names = [f"{name} {diagram.participants.get(name, '')}".lower() for name in event.participants]
            if needle in event.text.lower() or any(needle in name for name in names):
                self._selected = _event_key(index)
                return True
        return False

    def inspect(self) -> str:
        """Return the details of the selected node or event, or a hint when none is selected."""
        fields = " | ".join(f"{key}: {value}" for key, value in self._detail_fields)
        if self._selected is None:
            return fields or "No node selected. Press Tab or an arrow key to select a node."
        if isinstance(self._diagram, CanvasSequenceDiagram):
            description = self._describe_event(self._diagram, _event_index(self._selected))
            return f"{fields} | {description}" if fields else description
        node = self._diagram.nodes[self._selected]
        incoming = [edge.source for edge in self._diagram.edges if edge.target == node.node_id]
        outgoing = [edge.target for edge in self._diagram.edges if edge.source == node.node_id]
        subgraph = node.subgraph or "none"
        classes = ", ".join(node.classes) or "none"
        description = (
            f"id: {node.node_id} | label: {node.label} | shape: {node.shape.value} | "
            f"classes: {classes} | subgraph: {subgraph} | "
            f"in: {', '.join(incoming) or 'none'} | out: {', '.join(outgoing) or 'none'}"
        )
        return f"{fields} | {description}" if fields else description

    @staticmethod
    def _is_sensitive_key(key: str) -> bool:
        """Return True when a detail field name identifies credential material."""
        normalized = key.casefold().replace("-", "_").replace(" ", "_")
        return any(
            marker in normalized
            for marker in ("password", "passphrase", "secret", "token", "api_key", "credential")
        )

    @staticmethod
    def _describe_event(diagram: CanvasSequenceDiagram, index: int) -> str:
        """Return the kind, participants, and text of one sequence event."""
        event = diagram.events[index]
        names = " -> ".join(diagram.participants.get(name, name) for name in event.participants)
        return (
            f"event {index + 1} of {len(diagram.events)} | kind: {event.kind} | "
            f"participants: {names or 'none'} | text: {event.text or 'none'}"
        )

    def _sequence(self) -> tuple[tuple[Text, ...], tuple[tuple[int, int], ...]]:
        """Return the sequence rows and event spans. The layout is built once."""
        if self._sequence_layout is None:
            theme = CanvasTheme.named(self._options.theme)
            renderer = CanvasSequenceRenderer(
                CanvasGlyphs(
                    ascii_only=self._options.ascii_only or theme.ascii_only,
                    arrow_style=CanvasArrowStyle(self._options.arrow_style),
                )
            )
            self._sequence_layout = renderer.render_with_spans(self._diagram)
        return self._sequence_layout
