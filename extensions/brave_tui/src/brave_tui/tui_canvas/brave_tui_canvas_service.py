"""Parse, lay out, and render supported Mermaid diagram families for canvas commands."""

from __future__ import annotations

from dataclasses import replace

from brave_tui.tui_canvas.brave_tui_canvas_arrow_style import CanvasArrowStyle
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
from brave_tui.tui_canvas.brave_tui_canvas_theme import CanvasTheme
from brave_tui.tui_canvas.brave_tui_canvas_text_diagram import CanvasTextDiagram

NODE_WARNING_LIMIT = 500
_AUTO_ORDER = (CanvasDetailLevel.NORMAL, CanvasDetailLevel.COMPACT, CanvasDetailLevel.OVERVIEW)
_BASE_GAP = 4
_BASE_WRAP_WIDTH = 24
_BASE_NODE_PADDING = 1


class CanvasService:
    """Run the canvas pipeline. The CLI and the viewer both call this class."""

    def parse(
        self, source: str, options: CanvasRenderOptions
    ) -> CanvasDiagram | CanvasSequenceDiagram | CanvasTextDiagram:
        """Check the layout option, parse the source, and apply the direction option."""
        if options.layout not in LAYOUTS:
            raise CanvasError(
                CanvasErrorCategory.UNSUPPORTED,
                f"Layout {options.layout!r} is not supported.",
                fix=f"Pass one of {', '.join(LAYOUTS)}.",
            )
        diagram = self.validate(source)
        if options.direction == "source":
            return diagram
        if isinstance(diagram, CanvasTextDiagram):
            raise CanvasError(
                CanvasErrorCategory.UNSUPPORTED,
                f"The direction option does not apply to a {diagram.diagram_type} diagram.",
                fix="Remove --direction for render-only diagram types.",
            )
        if isinstance(diagram, CanvasSequenceDiagram):
            raise CanvasError(
                CanvasErrorCategory.UNSUPPORTED,
                "The direction option does not apply to a sequence diagram.",
                fix="Remove --direction. Sequence diagrams always run left to right.",
            )
        return replace(diagram, direction=CanvasDirection.parse(options.direction))

    def validate(self, source: str) -> CanvasDiagram | CanvasSequenceDiagram | CanvasTextDiagram:
        """Parse the source and return the diagram."""
        return CanvasParser().parse(source)

    def scene(
        self,
        diagram: CanvasDiagram,
        options: CanvasRenderOptions,
        detail: CanvasDetailLevel,
        *,
        horizontal_gap: int = _BASE_GAP,
        node_padding: int = _BASE_NODE_PADDING,
        wrap_width: int = _BASE_WRAP_WIDTH,
    ) -> CanvasScene:
        """Lay out a parsed diagram at one detail level."""
        warnings = list(diagram.warnings)
        if len(diagram.nodes) > NODE_WARNING_LIMIT:
            warnings.append(
                f"Diagram has {len(diagram.nodes)} nodes. Rendering above {NODE_WARNING_LIMIT} nodes is slow "
                "and may be unreadable."
            )
        metrics = CanvasMetrics(
            detail,
            wrap=options.wrap,
            wrap_width=wrap_width,
            padding=node_padding,
        )
        sizes = {node_id: metrics.size(node) for node_id, node in diagram.nodes.items()}
        layout = CanvasLayoutEngine().layout(diagram, sizes, horizontal_gap=horizontal_gap)
        theme = CanvasTheme.named(options.theme)
        renderer = CanvasRenderer(
            CanvasGlyphs(
                ascii_only=options.ascii_only or theme.ascii_only,
                arrow_style=CanvasArrowStyle(options.arrow_style),
            ),
            theme,
            metrics,
        )
        return CanvasScene(diagram, detail, layout, renderer, tuple(warnings))

    def scene_for_fit(
        self,
        diagram: CanvasDiagram,
        options: CanvasRenderOptions,
        detail: CanvasDetailLevel,
    ) -> CanvasScene:
        """Return a scene using the first adaptive profile that fits the configured bounds."""
        for gap, padding, wrap_width in self._fit_profiles(options):
            scene = self.scene(
                diagram,
                options,
                detail,
                horizontal_gap=gap,
                node_padding=padding,
                wrap_width=wrap_width,
            )
            if self.fits(scene.draw(), options):
                return scene
        return self.scene(diagram, options, detail)

    def render(self, source: str, options: CanvasRenderOptions) -> CanvasRenderResult:
        """Render the source at the largest detail level and tightest fit that satisfies the limits."""
        diagram = self.parse(source, options)
        if isinstance(diagram, CanvasTextDiagram):
            return self._render_text_diagram(diagram, options)
        if isinstance(diagram, CanvasSequenceDiagram):
            return self._render_sequence(diagram, options)
        for detail in self._levels(options.zoom):
            for gap, padding, wrap_width in self._fit_profiles(options):
                result = self.scene(
                    diagram,
                    options,
                    detail,
                    horizontal_gap=gap,
                    node_padding=padding,
                    wrap_width=wrap_width,
                ).draw()
                if self.fits(result, options):
                    return result
        raise CanvasError(
            CanvasErrorCategory.TERMINAL,
            f"The diagram does not fit the {options.width or 'unlimited'} by "
            f"{options.height or 'unlimited'} limit.",
            fix="Increase --width or --height, or pass a smaller --zoom level.",
        )

    def render_partial(self, source: str, options: CanvasRenderOptions) -> CanvasRenderResult:
        """Render complete statements and omit one unfinished trailing flowchart statement.

        This method is intended for callers that receive Mermaid source in chunks.
        It does not weaken final validation: only a syntax error on the final
        non-empty statement is treated as an incomplete fragment.
        """
        try:
            return self.render(source, options)
        except CanvasError as error:
            lines = source.splitlines()
            last_line = next(
                (
                    index
                    for index in range(len(lines) - 1, -1, -1)
                    if lines[index].strip() and not lines[index].strip().startswith("%%")
                ),
                None,
            )
            if (
                error.category is not CanvasErrorCategory.PARSE
                or error.message != "unexpected text in statement"
                or last_line is None
                or error.line != last_line + 1
            ):
                raise
            prefix = "\n".join(lines[:last_line])
            if not prefix.strip():
                raise
            result = self.render(prefix, options)
            warning = f"Partial source: omitted unfinished statement on line {last_line + 1}."
            return CanvasRenderResult(
                lines=result.lines,
                detail=result.detail,
                warnings=(*result.warnings, warning),
            )

    def _render_text_diagram(
        self,
        diagram: CanvasTextDiagram,
        options: CanvasRenderOptions,
    ) -> CanvasRenderResult:
        """Render a timeline, gantt, or kanban source as styled text rows."""
        theme = CanvasTheme.named(options.theme)
        from brave_tui.tui_canvas.brave_tui_canvas_text_diagram_renderer import CanvasTextDiagramRenderer

        rows = CanvasTextDiagramRenderer().render(
            diagram,
            theme,
            width=options.width,
            wrap=options.wrap,
        )
        warnings = list(diagram.warnings)
        if options.zoom != "auto":
            warnings.append(f"Zoom levels do not apply to render-only {diagram.diagram_type} diagrams.")
        result = CanvasRenderResult(rows, CanvasDetailLevel.NORMAL, tuple(warnings))
        if not self.fits(result, options):
            raise CanvasError(
                CanvasErrorCategory.TERMINAL,
                f"The {diagram.diagram_type} diagram is {result.width} by {result.height} cells. "
                f"The limit is {options.width or 'unlimited'} by {options.height or 'unlimited'}.",
                fix="Increase --width or --height, or enable --wrap.",
            )
        return result

    def _render_sequence(
        self,
        diagram: CanvasSequenceDiagram,
        options: CanvasRenderOptions,
    ) -> CanvasRenderResult:
        theme = CanvasTheme.named(options.theme)
        from brave_tui.tui_canvas.brave_tui_canvas_sequence_renderer import CanvasSequenceRenderer

        rows = CanvasSequenceRenderer(
            CanvasGlyphs(
                ascii_only=options.ascii_only or theme.ascii_only,
                arrow_style=CanvasArrowStyle(options.arrow_style),
            )
        ).render(
            diagram
        )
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
    def _fit_profiles(options: CanvasRenderOptions) -> tuple[tuple[int, int, int], ...]:
        """Reduce spacing and padding before reducing the label wrap width."""
        if options.zoom != "auto" or options.width is None:
            return ((_BASE_GAP, _BASE_NODE_PADDING, _BASE_WRAP_WIDTH),)
        profiles = [
            (_BASE_GAP, _BASE_NODE_PADDING, _BASE_WRAP_WIDTH),
            (2, _BASE_NODE_PADDING, _BASE_WRAP_WIDTH),
            (1, _BASE_NODE_PADDING, _BASE_WRAP_WIDTH),
            (1, 0, _BASE_WRAP_WIDTH),
        ]
        if options.wrap:
            profiles.extend((1, 0, width) for width in range(_BASE_WRAP_WIDTH - 1, 7, -1))
        return tuple(profiles)

    @staticmethod
    def fits(result: CanvasRenderResult, options: CanvasRenderOptions) -> bool:
        """Return True when the rendered rows are within the width and height limits."""
        if options.width is not None and result.width > options.width:
            return False
        return options.height is None or result.height <= options.height
