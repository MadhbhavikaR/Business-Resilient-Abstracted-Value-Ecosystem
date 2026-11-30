"""Tests for the canvas viewer session, the viewer app, and the canvas:tui guard."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from textual.app import App

from brave_tui.tui_canvas.brave_tui_canvas_cli_commands import CanvasCliCommands
from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_inline_diagram import CanvasInlineDiagram
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_viewer_app import CanvasViewerApp
from brave_tui.tui_canvas.brave_tui_canvas_viewer_screen import CanvasViewerScreen
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget
from doubles.extensions.brave_tui.not_a_terminal import NotATerminal

FLOW = "flowchart LR\nA[Start] --> B{Ok?}\nB -->|yes| C[Done]\n"


def _session(detail: CanvasDetailLevel | None = None) -> CanvasViewerSession:
    service = CanvasService()
    options = CanvasRenderOptions()
    diagram = service.parse(FLOW, options)
    return CanvasViewerSession(service, diagram, options, detail)


def test_inline_diagram_moves_selection_when_the_widget_receives_a_key() -> None:
    async def scenario() -> tuple[str | None, int]:
        session = _session()
        app = _DiagramHost()
        async with app.run_test() as pilot:
            await pilot.pause()
            widget = app.query_one("#diagram", DiagramCanvasWidget)
            CanvasInlineDiagram(session, widget).attach()
            widget.focus()
            await pilot.pause()
            await pilot.press("tab")
            await pilot.pause()
            return session.selected, widget.content_height

    selected, height = asyncio.run(scenario())

    assert selected == "B"
    assert height > 0


class _DiagramHost(App[None]):
    def compose(self):
        yield DiagramCanvasWidget(id="diagram")


def test_first_move_selects_the_first_node_in_reading_order() -> None:
    session = _session()
    session.next_node()
    assert session.selected == "A"


def test_arrow_keys_move_the_selection_through_the_viewer() -> None:
    async def scenario() -> tuple[str | None, str | None, str | None]:
        session = _session()
        app = CanvasViewerApp(session, animate=False)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("right")
            await pilot.pause()
            after_right = session.selected
            await pilot.press("l")
            await pilot.pause()
            after_l = session.selected
            await pilot.press("right")
            await pilot.pause()
            return after_right, after_l, session.selected

    after_right, after_l, after_last = asyncio.run(scenario())
    assert (after_right, after_l, after_last) == ("B", "C", "C")


def test_zoom_changes_the_detail_level_and_reset_returns_to_the_start() -> None:
    session = _session(CanvasDetailLevel.COMPACT)
    session.zoom(1)
    assert session.detail is CanvasDetailLevel.NORMAL
    session.zoom(10)
    assert session.detail is CanvasDetailLevel.DETAILED
    session.reset_zoom()
    assert session.detail is CanvasDetailLevel.COMPACT


def test_zoom_does_not_enter_a_detail_level_that_exceeds_the_width_limit() -> None:
    service = CanvasService()
    unlimited = CanvasRenderOptions()
    diagram = service.parse(FLOW, unlimited)
    normal_width = service.scene(diagram, unlimited, CanvasDetailLevel.NORMAL).draw().width
    detailed_width = service.scene(diagram, unlimited, CanvasDetailLevel.DETAILED).draw().width
    assert detailed_width > normal_width
    limited = CanvasRenderOptions(width=normal_width)
    session = CanvasViewerSession(service, diagram, limited, CanvasDetailLevel.NORMAL)
    session.zoom(1)
    assert session.detail is CanvasDetailLevel.NORMAL


def test_search_matches_a_label_without_regard_to_case() -> None:
    session = _session()
    assert session.search("DONE") is True
    assert session.selected == "C"
    assert session.search("nothing here") is False
    assert session.search("   ") is False


def test_select_rejects_an_unknown_node_with_a_fix_line() -> None:
    with pytest.raises(ValueError, match="fix:"):
        _session().select("missing")


def test_inspect_lists_the_incoming_and_outgoing_nodes() -> None:
    session = _session()
    session.select("B")
    text = session.inspect()
    assert "in: A" in text
    assert "out: C" in text
    assert "shape: diamond" in text


def test_canvas_tui_without_a_terminal_fails_with_exit_code_six(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    flow = tmp_path / "flow.mmd"
    flow.write_text(FLOW, encoding="utf-8")

    import brave_tui.tui_canvas.brave_tui_canvas_cli_commands as module

    monkeypatch.setattr(module.sys, "stdout", NotATerminal())
    command = next(
        c
        for c in CanvasCliCommands(CanvasService()).commands(
            {"canvas_default_theme": "default", "canvas_default_zoom": "auto"}
        )
        if c.name == "canvas:tui"
    )
    args = {p.name: (p.default or "") for p in command.parameters}
    args["file"] = str(flow)
    result = command.handler(args)
    assert result.exit_code == 6
    assert "fix:" in result.text


def test_viewer_search_box_selects_the_typed_node() -> None:
    async def _scenario() -> None:
        session = _session()
        async with CanvasViewerApp(session, animate=False).run_test() as pilot:
            await pilot.press("slash")
            await pilot.press(*"done")
            await pilot.press("enter")
            await pilot.pause()
        assert session.selected == "C"

    asyncio.run(_scenario())


def test_viewer_screen_closes_with_q_and_leaves_the_host_app_running() -> None:
    class _Host(App[None]):
        pass

    async def _scenario() -> tuple[bool, bool]:
        host = _Host()
        async with host.run_test() as pilot:
            host.push_screen(CanvasViewerScreen(_session(), animate=False))
            await pilot.pause()
            await pilot.press("q")
            await pilot.pause()
            return isinstance(host.screen, CanvasViewerScreen), host.is_running

    showing_viewer, host_running = asyncio.run(_scenario())
    assert (showing_viewer, host_running) == (False, True)
