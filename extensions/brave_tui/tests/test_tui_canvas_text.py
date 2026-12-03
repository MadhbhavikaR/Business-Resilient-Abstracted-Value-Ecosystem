"""Tests for terminal-safe Mermaid label text and cell placement."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_glyphs import CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_grid import CanvasGrid
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText


def test_wrap_prefers_camel_case_boundaries() -> None:
    assert CanvasText.wrap("deploymentConfiguration", 13) == ["deployment", "Configuration"]


def test_wrap_prefers_identifier_punctuation_and_acronym_boundaries() -> None:
    assert CanvasText.wrap("service.apiEndpoint", 10) == ["service.", "api", "Endpoint"]
    assert CanvasText.wrap("HTTPServerConfig", 8) == ["HTTP", "Server", "Config"]


def test_wrap_preserves_source_and_respects_cell_width_for_wide_text() -> None:
    source = "数据库服务名称"
    lines = CanvasText.wrap(source, 4)

    assert "".join(lines) == source
    assert all(CanvasText.width(line) <= 4 for line in lines)


def test_wrap_keeps_combining_marks_and_joined_emoji_together() -> None:
    source = "Cafe\u0301 👩‍💻"
    lines = CanvasText.wrap(source, 4)

    assert "".join(lines).replace(" ", "") == source.replace(" ", "")
    assert "Cafe\u0301" in lines
    assert "👩‍💻" in lines


def test_sanitize_preserves_emoji_joiners_and_removes_terminal_controls() -> None:
    assert CanvasText.sanitize("👩‍💻\x1b[31m") == "👩‍💻"
    assert CanvasText.sanitize("label\x1b]0;hidden title\x07") == "label"


def test_sanitize_redacts_secret_like_assignments() -> None:
    assert CanvasText.sanitize("api_key=private123 password: hidden") == (
        "api_key=[redacted] password: [redacted]"
    )


def test_grid_places_wide_glyphs_by_terminal_cell() -> None:
    grid = CanvasGrid(5, 1)
    grid.lock_text(0, 0, "界A", "label")

    row = grid.rows(CanvasGlyphs(ascii_only=False))[0]
    rendered = "".join(char for char, _role in row)

    assert rendered == "界A  "
    assert CanvasText.width(rendered) == 5
