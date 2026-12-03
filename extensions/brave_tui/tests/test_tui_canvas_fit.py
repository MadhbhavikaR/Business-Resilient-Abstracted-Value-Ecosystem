"""Tests for adaptive width fitting in the Mermaid canvas."""

from __future__ import annotations

import pytest

from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService


FLOW = """flowchart LR
A[Application Gateway] --> B[Authentication Service]
B --> C[Configuration Manager]
C --> D[Deployment Controller]
"""


def test_auto_fit_reduces_layout_spacing_before_label_wrap() -> None:
    service = CanvasService()
    options = CanvasRenderOptions()
    diagram = service.parse(FLOW, options)
    standard = service.scene(diagram, options, CanvasDetailLevel.NORMAL).draw()
    compact_spacing = service.scene(
        diagram,
        options,
        CanvasDetailLevel.NORMAL,
        horizontal_gap=1,
        node_padding=0,
    ).draw()
    assert compact_spacing.width < standard.width
    fitted = service.render(FLOW, CanvasRenderOptions(width=compact_spacing.width))
    assert fitted.detail is CanvasDetailLevel.NORMAL
    assert fitted.width <= compact_spacing.width


def test_explicit_zoom_does_not_change_layout_to_force_a_fit() -> None:
    service = CanvasService()
    standard = service.render(FLOW, CanvasRenderOptions(zoom="normal"))
    with pytest.raises(CanvasError, match="does not fit"):
        service.render(FLOW, CanvasRenderOptions(zoom="normal", width=standard.width - 1))


def test_auto_fit_preserves_the_requested_terminal_cell_width() -> None:
    result = CanvasService().render(FLOW, CanvasRenderOptions(width=45))
    assert result.width <= 45
