"""Tests for the diagram canvas navigator and widget."""

from __future__ import annotations

import asyncio

import pytest
from rich.text import Text

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.markup_parsing_service import MarkupParsingService
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_navigator import DiagramCanvasNavigator
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_node_changed import (
    DiagramCanvasNodeChanged,
)
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_region import DiagramCanvasRegion
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget
from doubles.brave_tui_sdk.diagram_canvas_host_app import DiagramCanvasHostApp


def _regions() -> dict[str, DiagramCanvasRegion]:
    return {
        "a": DiagramCanvasRegion("a", 0, 0, 5, 3),
        "b": DiagramCanvasRegion("b", 10, 0, 5, 3),
        "c": DiagramCanvasRegion("c", 0, 6, 5, 3),
    }


def test_neighbour_moves_to_the_closest_region_in_the_direction() -> None:
    regions = _regions()
    assert DiagramCanvasNavigator.neighbour(regions, "a", "right") == "b"
    assert DiagramCanvasNavigator.neighbour(regions, "a", "down") == "c"
    assert DiagramCanvasNavigator.neighbour(regions, "b", "left") == "a"
    assert DiagramCanvasNavigator.neighbour(regions, "a", "left") is None


def test_neighbour_rejects_an_unknown_direction() -> None:
    with pytest.raises(ValueError, match="fix:"):
        DiagramCanvasNavigator.neighbour(_regions(), "a", "diagonal")


def test_at_returns_the_region_under_a_cell() -> None:
    regions = _regions()
    assert DiagramCanvasNavigator.at(regions, 11, 1) == "b"
    assert DiagramCanvasNavigator.at(regions, 7, 1) is None


def test_show_rejects_a_selected_key_that_is_not_on_the_canvas() -> None:
    async def _scenario() -> None:
        async with DiagramCanvasHostApp().run_test() as pilot:
            widget = pilot.app.query_one(DiagramCanvasWidget)
            with pytest.raises(ValueError, match="fix:"):
                widget.show([Text("x")], _regions(), selected="missing")

    asyncio.run(_scenario())


def test_ensure_visible_scrolls_to_the_selected_region_and_clamps() -> None:
    lines = [Text("x" * 30) for _ in range(20)]
    regions = {"far": DiagramCanvasRegion("far", 20, 15, 5, 3)}

    async def _scenario() -> None:
        async with DiagramCanvasHostApp().run_test(size=(10, 5)) as pilot:
            widget = pilot.app.query_one(DiagramCanvasWidget)
            widget.show(lines, regions, selected="far")
            await pilot.pause()
            assert widget.offset == (15, 13)
            widget.pan(100, 100)
            assert widget.offset == (widget.content_width - 10, widget.content_height - 5)
            widget.pan(-1000, -1000)
            assert widget.offset == (0, 0)

    asyncio.run(_scenario())


class _RecordingCanvasApp(DiagramCanvasHostApp):
    """Host app that records the node changes the canvas posts."""

    def __init__(self) -> None:
        super().__init__()
        self.changes: list[tuple[str, bool]] = []

    def on_diagram_canvas_node_changed(self, message: DiagramCanvasNodeChanged) -> None:
        self.changes.append((message.key, message.activated))


def test_keys_move_cycle_and_activate_the_selection() -> None:
    async def _scenario() -> None:
        async with _RecordingCanvasApp().run_test() as pilot:
            widget = pilot.app.query_one(DiagramCanvasWidget)
            widget.show([Text("x" * 20) for _ in range(10)], _regions(), selected="a")
            widget.focus()
            await pilot.pause()
            await pilot.press("right", "down", "tab", "shift+tab", "enter")
            await pilot.pause()
            assert pilot.app.changes == [
                ("b", False),
                ("c", False),
                ("a", False),
                ("c", False),
                ("c", True),
            ]

    asyncio.run(_scenario())


def test_arrow_key_with_no_selection_chooses_the_first_region_in_reading_order() -> None:
    async def _scenario() -> None:
        async with _RecordingCanvasApp().run_test() as pilot:
            widget = pilot.app.query_one(DiagramCanvasWidget)
            widget.show([Text("x" * 20) for _ in range(10)], _regions())
            widget.focus()
            await pilot.pause()
            await pilot.press("right")
            await pilot.pause()
            assert pilot.app.changes == [("a", False)]

    asyncio.run(_scenario())


def test_zoom_keys_and_ctrl_wheel_send_a_delta_to_the_zoom_handler() -> None:
    deltas: list[int] = []

    async def _scenario() -> None:
        async with DiagramCanvasHostApp().run_test() as pilot:
            widget = pilot.app.query_one(DiagramCanvasWidget)
            widget.set_zoom_handler(deltas.append)
            widget.show([Text("x" * 20) for _ in range(10)], _regions())
            widget.focus()
            await pilot.pause()
            await pilot.press("plus", "minus", "r")
            await pilot.pause()

    asyncio.run(_scenario())

    assert deltas == [1, -1, 0]


def test_canvas_diagram_tag_builds_an_empty_canvas_for_the_host_to_fill() -> None:
    registry = create_default_registry()
    (node,) = MarkupParsingService.parse_markup('<canvas-diagram id="map"></canvas-diagram>', registry)
    widget = registry.require("canvas-diagram").factory(node, None)
    assert isinstance(widget, DiagramCanvasWidget)
    assert widget.content_height == 0
