"""Tests for the Mermaid canvas adapter behind the TUI SDK canvas namespace."""

from __future__ import annotations

import pytest

from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_inline_diagram import CanvasInlineDiagram
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_sdk_adapter import CanvasSdkAdapter
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_viewer_screen import CanvasViewerScreen
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession

FLOW = "flowchart LR\nA[Plan] --> B[Build]\n"


def _adapter(pushed: list[object] | None = None, bound: list[object] | None = None) -> CanvasSdkAdapter:
    def bind_widget(screen_id, element_id, bind):
        if bound is not None:
            bound.append((screen_id, element_id, bind))

    return CanvasSdkAdapter((pushed if pushed is not None else []).append, bind_widget)


def test_sdk_adapter_renders_node_labels_as_plain_text() -> None:
    rendered = _adapter().render_mermaid(FLOW, direction="TB", ascii_only=True)

    assert "Plan" in rendered
    assert "Build" in rendered
    assert "\x1b[" not in rendered


def test_sdk_adapter_rejects_invalid_source_with_fix_line() -> None:
    with pytest.raises(ValueError, match="fix:"):
        _adapter().render_mermaid("not a diagram")


def test_sdk_adapter_open_viewer_pushes_a_viewer_screen() -> None:
    pushed: list[object] = []

    _adapter(pushed).open_viewer(FLOW, direction="TB")

    assert len(pushed) == 1
    assert isinstance(pushed[0], CanvasViewerScreen)


def test_sdk_adapter_open_viewer_rejects_invalid_source_without_pushing() -> None:
    pushed: list[object] = []

    with pytest.raises(ValueError, match="fix:"):
        _adapter(pushed).open_viewer("not a diagram")

    assert pushed == []


def test_sdk_adapter_attach_diagram_binds_a_widget_callback() -> None:
    bound: list[object] = []

    _adapter(bound=bound).attach_diagram("screen", "diagram", FLOW, direction="TB")

    assert len(bound) == 1
    assert bound[0][:2] == ("screen", "diagram")
    assert callable(bound[0][2])


class _FakeCanvasWidget:
    def __init__(self) -> None:
        self.zoom_handler = None

    def set_selection_handler(self, handler) -> None:
        self.selection_handler = handler

    def set_zoom_handler(self, handler) -> None:
        self.zoom_handler = handler

    def show(self, lines, regions, selected=None) -> None:
        self.shown = (tuple(lines), selected)


def test_inline_diagram_zoom_keys_change_the_detail_level_and_redraw() -> None:
    service = CanvasService()
    diagram = service.parse(FLOW, CanvasRenderOptions())
    session = CanvasViewerSession(service, diagram, CanvasRenderOptions(), CanvasDetailLevel.NORMAL)
    widget = _FakeCanvasWidget()
    CanvasInlineDiagram(session, widget).attach()

    widget.zoom_handler(1)
    assert session.detail is CanvasDetailLevel.DETAILED

    widget.zoom_handler(-2)
    assert session.detail is CanvasDetailLevel.COMPACT

    widget.zoom_handler(0)
    assert session.detail is CanvasDetailLevel.NORMAL
    assert widget.shown[1] is not None


def test_sdk_adapter_attach_diagram_rejects_invalid_source_without_binding() -> None:
    bound: list[object] = []

    with pytest.raises(ValueError, match="fix:"):
        _adapter(bound=bound).attach_diagram("screen", "diagram", "not a diagram")

    assert bound == []


def test_sdk_adapter_attach_diagram_rejects_a_diagram_wider_than_the_width_limit() -> None:
    bound: list[object] = []
    with pytest.raises(ValueError, match="fix:"):
        _adapter(bound=bound).attach_diagram("screen", "diagram", FLOW, width=3)
    assert bound == []


def test_sdk_adapter_attach_diagram_rejects_a_non_canvas_element() -> None:
    bound: list[object] = []
    _adapter(bound=bound).attach_diagram("screen", "diagram", FLOW)
    _, _, bind = bound[0]

    with pytest.raises(ValueError, match="canvas-diagram"):
        bind(object())
