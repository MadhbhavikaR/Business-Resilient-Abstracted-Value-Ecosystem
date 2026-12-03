"""Regression coverage for large, dense, tall, and narrow Mermaid diagrams."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession


def test_tall_diagram_falls_back_to_compact_rows_within_height_limit() -> None:
    statements = ["flowchart TB"]
    statements.extend(f"N{index}[Node {index}] --> N{index + 1}[Node {index + 1}]" for index in range(29))
    statements.append("N29[Node 29]")
    result = CanvasService().render("\n".join(statements), CanvasRenderOptions(height=65))

    assert result.detail is CanvasDetailLevel.COMPACT
    assert result.height <= 65


def test_dense_fanout_uses_adaptive_spacing_to_fit_a_narrow_width() -> None:
    statements = ["flowchart LR", "root[Root]"]
    statements.extend(f"root --> N{index}[Node {index}]" for index in range(40))
    result = CanvasService().render("\n".join(statements), CanvasRenderOptions(width=170))

    assert len(CanvasService().validate("\n".join(statements)).nodes) == 41
    assert result.width <= 170


def test_large_graph_keeps_all_nodes_and_edges() -> None:
    statements = ["flowchart LR"]
    statements.extend(
        f"N{index}[Service {index}] --> N{index + 1}[Service {index + 1}]"
        for index in range(119)
    )
    diagram = CanvasService().validate("\n".join(statements))

    assert len(diagram.nodes) == 120
    assert len(diagram.edges) == 119


def test_interactive_session_uses_the_same_adaptive_fit_as_static_rendering() -> None:
    statements = ["flowchart LR", "root[Root]"]
    statements.extend(f"root --> N{index}[Node {index}]" for index in range(40))
    source = "\n".join(statements)
    options = CanvasRenderOptions(width=170)
    service = CanvasService()
    diagram = service.parse(source, options)
    detail = service.render(source, options).detail
    session = CanvasViewerSession(service, diagram, options, detail)

    assert session.scene.draw().width <= 170
    assert len(session.regions) == 41
