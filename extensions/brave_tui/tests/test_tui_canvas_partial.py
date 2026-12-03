"""Tests for rendering complete statements from partial Mermaid source."""

from __future__ import annotations

import pytest
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService


def test_partial_render_omits_only_an_incomplete_trailing_statement() -> None:
    source = "flowchart LR\nA[Start] --> B[Ready]\nB -->"
    result = CanvasService().render_partial(source, CanvasRenderOptions())
    assert "Start" in result.to_plain()
    assert "Ready" in result.to_plain()
    assert result.warnings[-1] == "Partial source: omitted unfinished statement on line 3."


def test_partial_render_keeps_valid_trailing_statements() -> None:
    source = "flowchart LR\nA[Start] --> B[Ready]\n"
    result = CanvasService().render_partial(source, CanvasRenderOptions())
    assert "Ready" in result.to_plain()
    assert not result.warnings


def test_partial_render_does_not_hide_an_earlier_parse_error() -> None:
    source = "flowchart LR\nA --> B\nnot valid syntax\nC -->"
    with pytest.raises(CanvasError):
        CanvasService().render_partial(source, CanvasRenderOptions())
