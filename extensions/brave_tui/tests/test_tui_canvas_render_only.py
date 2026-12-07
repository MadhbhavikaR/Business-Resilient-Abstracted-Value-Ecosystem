"""Tests for render-only Mermaid timeline, gantt, and kanban support."""

from __future__ import annotations

import pytest

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_text_diagram import CanvasTextDiagram

TIMELINE = """timeline
title Platform milestones
section Launch
2025 : Private preview
2026 : General availability
"""

GANTT = """gantt
title Delivery plan
dateFormat YYYY-MM-DD
section Build
Research :done, research, 2025-01-01, 3d
Release :active, release, after research, 5d
"""

KANBAN = """kanban
  Todo
    [Document API]
    [Add tests]
  Doing
    [Ship renderer]
"""


@pytest.mark.parametrize(
    ("source", "diagram_type", "expected_items"),
    (
        (TIMELINE, "timeline", 2),
        (GANTT, "gantt", 2),
        (KANBAN, "kanban", 3),
    ),
)
def test_render_only_diagrams_parse_and_render(
    source: str,
    diagram_type: str,
    expected_items: int,
) -> None:
    service = CanvasService()
    diagram = service.parse(source, CanvasRenderOptions())

    assert isinstance(diagram, CanvasTextDiagram)
    assert diagram.diagram_type == diagram_type
    assert diagram.item_count == expected_items

    result = service.render(source, CanvasRenderOptions())
    assert result.lines
    assert result.width > 0
    assert result.height > 0
    assert diagram_type in source


def test_render_only_gantt_reports_ignored_axis_metadata() -> None:
    result = CanvasService().render(GANTT, CanvasRenderOptions())

    assert any("dateFormat" in warning for warning in result.warnings)
    assert "Research" in result.to_plain()
    assert "Release" in result.to_plain()


def test_render_only_diagrams_wrap_to_terminal_cell_width() -> None:
    result = CanvasService().render(TIMELINE, CanvasRenderOptions(width=18))

    assert result.width <= 18
    assert "General" in result.to_plain()


def test_render_only_diagrams_reject_graph_direction_override() -> None:
    with pytest.raises(CanvasError, match="does not apply"):
        CanvasService().parse(TIMELINE, CanvasRenderOptions(direction="LR"))


def test_render_only_diagram_requires_at_least_one_item() -> None:
    with pytest.raises(CanvasError, match="no renderable items"):
        CanvasService().parse("timeline\ntitle Empty\n", CanvasRenderOptions())


def test_kanban_card_must_be_nested_under_a_column() -> None:
    source = "kanban\n  [Orphan card]\n"
    with pytest.raises(CanvasError, match="outside BRAVE"):
        CanvasService().parse(source, CanvasRenderOptions())
