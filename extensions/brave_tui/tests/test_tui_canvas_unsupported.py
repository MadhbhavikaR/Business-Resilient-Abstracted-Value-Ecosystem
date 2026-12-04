"""Tests for explicit unsupported Mermaid type diagnostics."""

from __future__ import annotations

import pytest

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_parser import CanvasParser


@pytest.mark.parametrize(
    "diagram_type",
    ("pie", "journey", "gitGraph", "quadrantChart", "requirementDiagram", "sankey", "xychart-beta"),
)
def test_unsupported_diagram_families_have_actionable_type_errors(diagram_type: str) -> None:
    with pytest.raises(CanvasError, match="not supported") as captured:
        CanvasParser().parse(f"{diagram_type}\n")

    assert captured.value.category is CanvasErrorCategory.UNSUPPORTED
    assert captured.value.fix
