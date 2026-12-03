"""Tests for semantic Mermaid canvas themes."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_theme import CanvasTheme
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession

FLOW = "flowchart TD\nA[Start] --> B[Finish]\n"


def test_every_theme_defines_a_visible_selected_style() -> None:
    for name in CanvasTheme.names():
        assert CanvasTheme.named(name).style("selected")


def test_theme_roles_remain_independent_from_rich_style_names() -> None:
    theme = CanvasTheme.named("default")
    assert set(theme.styles) == {
        "node",
        "selected",
        "edge",
        "arrow",
        "label",
        "subgraph",
        "title",
    }
    assert theme.style("node") == "cyan"
    assert theme.style("edge") == "white"


def test_ascii_theme_forces_ascii_glyphs() -> None:
    rendered = CanvasService().render(FLOW, CanvasRenderOptions(theme="ascii"))
    assert rendered.to_plain().isascii()


def test_high_contrast_theme_is_available() -> None:
    theme = CanvasTheme.named("high-contrast")
    assert theme.style("selected") == "reverse bold"
    assert theme.style("label")


def test_ascii_theme_uses_ascii_glyphs_in_the_interactive_sequence_view() -> None:
    source = "sequenceDiagram\nAlice->>Bob: Hello\n"
    service = CanvasService()
    options = CanvasRenderOptions(theme="ascii")
    session = CanvasViewerSession(service, service.parse(source, options), options)

    assert all(line.plain.isascii() for line in session.lines())
