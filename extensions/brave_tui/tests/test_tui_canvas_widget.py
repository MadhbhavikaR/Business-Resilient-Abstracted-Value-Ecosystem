"""Tests for the reusable diagram canvas widget's pointer and viewport behaviour."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from rich.text import Text
from textual.app import App

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_region import DiagramCanvasRegion
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget


class _CanvasHost(App[None]):
    def compose(self):
        yield DiagramCanvasWidget(id="diagram")


def test_mouse_click_selects_and_double_click_activates_the_hit_region() -> None:
    async def scenario() -> list[tuple[str, bool]]:
        notifications: list[tuple[str, bool]] = []
        async with _CanvasHost().run_test() as pilot:
            widget = pilot.app.query_one("#diagram", DiagramCanvasWidget)
            widget.set_selection_handler(lambda key, activated: notifications.append((key, activated)))
            widget.show(
                [Text(" " * 20), Text("  target"), Text(" " * 20)],
                {"target": DiagramCanvasRegion("target", 2, 1, 6, 1)},
            )
            widget.on_click(SimpleNamespace(x=3, y=1, chain=1))
            widget.on_click(SimpleNamespace(x=3, y=1, chain=2))
            await pilot.pause()
        return notifications

    assert asyncio.run(scenario()) == [("target", False), ("target", True)]


def test_viewport_pan_clamps_to_content_and_scroll_to_rejects_negative_coordinates() -> None:
    async def scenario() -> tuple[tuple[int, int], tuple[int, int]]:
        async with _CanvasHost().run_test() as pilot:
            widget = pilot.app.query_one("#diagram", DiagramCanvasWidget)
            widget.show([Text("x" * 160) for _ in range(50)], {})
            widget.pan(12, 7)
            first = widget.offset
            widget.pan(1000, 1000)
            maximum = widget.offset
            with pytest.raises(ValueError, match="non-negative"):
                widget.scroll_to(-1, 0)
            return first, maximum

    first, maximum = asyncio.run(scenario())
    assert first == (12, 7)
    assert maximum[0] > 0
    assert maximum[1] > 0
    assert maximum[0] < 160
    assert maximum[1] < 50
