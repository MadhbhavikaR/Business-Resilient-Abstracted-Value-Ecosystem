"""Parse, lay out, and render a Mermaid diagram for the canvas commands."""

from __future__ import annotations

from dataclasses import replace

from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_direction import CanvasDirection
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_glyphs import CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_layout_engine import CanvasLayoutEngine
from brave_tui.tui_canvas.brave_tui_canvas_metrics import CanvasMetrics
from brave_tui.tui_canvas.brave_tui_canvas_parser import CanvasParser
from brave_tui.tui_canvas.brave_tui_canvas_render_options import LAYOUTS, CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_render_result import CanvasRenderResult
from brave_tui.tui_canvas.brave_tui_canvas_renderer import CanvasRenderer
from brave_tui.tui_canvas.brave_tui_canvas_scene import CanvasScene
from brave_tui.tui_canvas.brave_tui_canvas_sequence_diagram import CanvasSequenceDiagram
from brave_tui.tui_canvas.brave_tui_canvas_sequence_renderer import CanvasSequenceRenderer
from brave_tui.tui_canvas.brave_tui_canvas_theme import CanvasTheme

NODE_WARNING_LIMIT = 500
_AUTO_ORDER = (CanvasDetailLevel.NORMAL, CanvasDetailLevel.COMPACT, CanvasDetailLevel.OVERVIEW)


class CanvasService:
    """Run the canvas pipeline. The CLI and the viewer both call this class."""

    def parse(self, source: str, options: CanvasRenderOptions) -> CanvasDiagram | CanvasSequenceDiagram:
        """Check the layout option, parse the source, and apply the direction option.

        Args:
            source: Mermaid diagram text.
            options: Render settings. ``direction`` replaces the header direction of a graph diagram.

        Returns:
            The parsed diagram.

        Raises:
            CanvasError: The layout is unsupported, the direction does not apply, or the source has a
                syntax or support error.

        """
        if options.layout not in LAYOUTS:
            raise CanvasError(
                CanvasErrorCategory.UNSUPPORTED,
                f"Layout {options.layout!r} is not supported.",
                fix=f"Pass one of {', '.join(LAYOUTS)}.",
            )
        diagram = self.validate(source)
        if options.direction == "source":
            return diagram
        if isinstance(diagram, CanvasSequenceDiagram):
            raise CanvasError(
                CanvasErrorCategory.UNSUPPORTED,
                "The direction option does not apply to a sequence diagram.",
                fix="Remove --direction. Sequence diagrams always run left to right.",
            )
        return replace(diagram, direction=CanvasDirection.parse(options.direction))

    def validate(self, source: str) -> CanvasDiagram | CanvasSequenceDiagram:
        """Parse the source and return the diagram.

        Args:
            source: Mermaid diagram text.

        Returns:
            The parsed diagram.

        Raises:
            CanvasError: The source has a syntax or support error.

        """
        return CanvasParser().parse(source)

    def scene(
        self, diagram: CanvasDiagram, options: CanvasRenderOptions, detail: CanvasDetailLevel
    ) -> CanvasScene:
        """Lay out a parsed diagram at one detail level.

        Args:
            diagram: Diagram from ``parse``.
            options: Render settings. ``theme``, ``ascii_only``, and ``wrap`` apply.
            detail: Detail level of the layout.

        Returns:
            A scene that can draw any selection without another layout.

        """
        warnings = list(diagram.warnings)
        if len(diagram.nodes) > NODE_WARNING_LIMIT:
            warnings.append(
                f"Diagram has {len(diagram.nodes)} nodes. Rendering above {NODE_WARNING_LIMIT} nodes is slow "
                "and may be unreadable."
            )
        metrics = CanvasMetrics(detail, wrap=options.wrap)
        sizes = {node_id: metrics.size(node) for node_id, node in diagram.nodes.items()}
        layout = CanvasLayoutEngine().layout(diagram, sizes)
        renderer = CanvasRenderer(
            CanvasGlyphs(ascii_only=options.ascii_only),
            CanvasTheme.named(options.theme),
            metrics,
        )
        return CanvasScene(diagram, detail, layout, renderer, tuple(warnings))

    def render(self, source: str, options: CanvasRenderOptions) -> CanvasRenderResult:
        """Render the source at the largest detail level that fits the limits.

        Sequence diagrams have one fixed layout, so ``zoom`` does not change them.

        Args:
            source: Mermaid diagram text.
            options: Render settings.

        Returns:
            The rendered rows and the detail level used.

        Raises:
            CanvasError: The layout is unsupported, the layout fails, or no detail level fits.

        """
        diagram = self.parse(source, options)
        if isinstance(diagram, CanvasSequenceDiagram):
            return self._render_sequence(diagram, options)
        for detail in self._levels(options.zoom):
            result = self.scene(diagram, options, detail).draw()
            if self.fits(result, options):
                return result
        raise CanvasError(
            CanvasErrorCategory.TERMINAL,
            f"The diagram does not fit the {options.width or 'unlimited'} by "
            f"{options.height or 'unlimited'} limit.",
            fix="Increase --width or --height, or pass a smaller --zoom level.",
        )

    def _render_sequence(
        self, diagram: CanvasSequenceDiagram, options: CanvasRenderOptions
    ) -> CanvasRenderResult:
        rows = CanvasSequenceRenderer(CanvasGlyphs(ascii_only=options.ascii_only)).render(diagram)
        result = CanvasRenderResult(rows, CanvasDetailLevel.NORMAL, tuple(diagram.warnings))
        if not self.fits(result, options):
            raise CanvasError(
                CanvasErrorCategory.TERMINAL,
                f"The sequence diagram is {result.width} by {result.height} cells. "
                f"The limit is {options.width or 'unlimited'} by {options.height or 'unlimited'}.",
                fix="Increase --width or --height.",
            )
        return result

    @staticmethod
    def _levels(zoom: str) -> tuple[CanvasDetailLevel, ...]:
        if zoom == "auto":
            return _AUTO_ORDER
        return (CanvasDetailLevel(zoom),)

    @staticmethod
    def fits(result: CanvasRenderResult, options: CanvasRenderOptions) -> bool:
        """Return True when the rendered rows are within the width and height limits."""
        if options.width is not None and result.width > options.width:
            return False
        return options.height is None or result.height <= options.height
