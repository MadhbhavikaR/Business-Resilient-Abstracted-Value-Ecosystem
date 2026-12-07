"""Tests for Mermaid mindmap parsing, rendering, and selection."""

from __future__ import annotations

import pytest

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession

MINDMAP = """mindmap
  root((BRAVE))
    Runtime
      Commands
      Workflows
    Extensions
      TUI
      Plugins
"""


def test_mindmap_parses_indentation_into_parent_child_edges() -> None:
    diagram = CanvasService().validate(MINDMAP)
    assert diagram.nodes["mindmap_brave"].label == "BRAVE"
    edges = {(edge.source, edge.target) for edge in diagram.edges}
    assert ("mindmap_brave", "mindmap_runtime") in edges
    assert ("mindmap_runtime", "mindmap_commands") in edges
    assert ("mindmap_brave", "mindmap_extensions") in edges


def test_mindmap_renders_and_exposes_stable_selectable_node_ids() -> None:
    service = CanvasService()
    diagram = service.parse(MINDMAP, CanvasRenderOptions())
    session = CanvasViewerSession(service, diagram, CanvasRenderOptions())
    assert "mindmap_workflows" in session.regions
    session.select("mindmap_plugins")
    assert session.selected == "mindmap_plugins"
    assert "Plugins" in session.inspect()


def test_mindmap_rejects_a_second_root_with_a_source_location() -> None:
    source = "mindmap\nroot\nother\n"
    with pytest.raises(CanvasError, match="one indented tree") as error:
        CanvasService().validate(source)

    assert error.value.line == 3


def test_mindmap_node_ids_do_not_collide_with_duplicate_suffix_labels() -> None:
    source = "mindmap\nroot\n  A\n  A\n  A_2\n"
    diagram = CanvasService().validate(source)

    assert len(diagram.nodes) == 4
    assert len(set(diagram.nodes)) == 4
    assert diagram.nodes["mindmap_a"].label == "A"
    assert diagram.nodes["mindmap_a_2"].label == "A"
    assert diagram.nodes["mindmap_a_2_2"].label == "A_2"
