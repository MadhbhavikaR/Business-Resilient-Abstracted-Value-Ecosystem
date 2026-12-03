"""Regression tests for Mermaid architecture-beta and block-beta subsets."""

from __future__ import annotations

import pytest

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_direction import CanvasDirection
from brave_tui.tui_canvas.brave_tui_canvas_shape import CanvasShape

ARCHITECTURE = """architecture-beta
group cloud(cloud)[Cloud]
service api(server)[API] in cloud
service db(database)[Database] in cloud
junction join
api:R --> L:db
db:B -.-> T:join
"""

BLOCK = """%% Generated block view
block-beta
columns 2
A[API]
B[Database]
A --> B
space:2
"""


def test_architecture_beta_maps_components_groups_and_links_to_graph_semantics() -> None:
    diagram = CanvasService().parse(ARCHITECTURE, CanvasRenderOptions())

    assert diagram.direction is CanvasDirection.LR
    assert diagram.nodes["api"].shape is CanvasShape.RECTANGLE
    assert diagram.nodes["db"].shape is CanvasShape.DATABASE
    assert diagram.nodes["join"].shape is CanvasShape.DIAMOND
    assert diagram.nodes["api"].subgraph == "cloud"
    assert diagram.subgraphs["cloud"].members == ["api", "db"]
    assert [(edge.source, edge.target, edge.arrow) for edge in diagram.edges] == [
        ("api", "db", True),
        ("db", "join", True),
    ]


def test_architecture_beta_rejects_links_to_undeclared_components() -> None:
    source = "architecture-beta\\nservice api(server)[API]\\napi:R --> L:db\\n"
    with pytest.raises(CanvasError, match="undeclared component"):
        CanvasService().parse(source, CanvasRenderOptions())


def test_block_beta_uses_graph_selection_and_warns_about_unrepresented_layout() -> None:
    service = CanvasService()
    diagram = service.parse(BLOCK, CanvasRenderOptions())
    rendered = service.render(BLOCK, CanvasRenderOptions())

    assert set(diagram.nodes) == {"A", "B"}
    assert [(edge.source, edge.target) for edge in diagram.edges] == [("A", "B")]
    assert any("columns are advisory" in warning for warning in diagram.warnings)
    assert any("spacer geometry" in warning for warning in diagram.warnings)
    assert "API" in rendered.to_plain()


def test_block_beta_rejects_multiple_declarations_on_one_line() -> None:
    source = "block-beta\\ncolumns 2\\nA B C\\n"
    with pytest.raises(CanvasError, match="one node declaration per line"):
        CanvasService().parse(source, CanvasRenderOptions())
