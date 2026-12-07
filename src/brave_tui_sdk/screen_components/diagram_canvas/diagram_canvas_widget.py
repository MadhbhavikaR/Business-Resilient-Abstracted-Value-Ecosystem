"""Scrollable widget that shows text rows and reports clicks on selectable regions."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from rich.text import Text
from textual import events
from textual.binding import Binding
from textual.widget import Widget

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_node_changed import (
    DiagramCanvasNodeChanged,
)
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_navigator import DiagramCanvasNavigator
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_region import DiagramCanvasRegion

_SCROLL_STEP = 3


class DiagramCanvasWidget(Widget):
    """Show rows of styled text in a viewport. The caller owns the selection.

    Keys move the selection and post ``DiagramCanvasNodeChanged``. The widget
    does not draw the selection. The caller draws the rows with the selected
    region highlighted, then calls ``show`` again.
    """

    can_focus = True
    BINDINGS = [
        Binding("left,h", "move('left')", "Left", show=False),
        Binding("right,l", "move('right')", "Right", show=False),
        Binding("up,k", "move('up')", "Up", show=False),
        Binding("down,j", "move('down')", "Down", show=False),
        Binding("tab", "cycle(1)", "Next node", show=False),
        Binding("shift+tab", "cycle(-1)", "Previous node", show=False),
        Binding("enter", "activate", "Inspect", show=False),
        Binding("escape", "back", "Back", show=False),
        Binding("plus,equals_sign", "zoom(1)", "Zoom in", show=False),
        Binding("minus", "zoom(-1)", "Zoom out", show=False),
        Binding("r", "zoom(0)", "Reset zoom", show=False),
    ]
    DEFAULT_CSS = """
    DiagramCanvasWidget {
        width: 1fr;
        height: 1fr;
        overflow: hidden;
    }
    """

    def __init__(self, **kwargs: Any) -> None:
        """Create an empty canvas.

        Args:
            **kwargs: Options passed to ``Widget``, such as ``name`` or ``id``.

        """
        super().__init__(**kwargs)
        self._lines: list[Text] = []
        self._regions: dict[str, DiagramCanvasRegion] = {}
        self._selected: str | None = None
        self._offset_x = 0
        self._offset_y = 0
        self._selection_handler: Callable[[str, bool], None] | None = None
        self._zoom_handler: Callable[[int], None] | None = None
        self._back_handler: Callable[[], None] | None = None

    def set_selection_handler(self, handler: Callable[[str, bool], None] | None) -> None:
        """Call ``handler(key, activated)`` on every selection, in addition to the message.

        Args:
            handler: Called with the region key and whether it was activated. None removes it.

        """
        self._selection_handler = handler

    def set_back_handler(self, handler: Callable[[], None] | None) -> None:
        """Call handler when Escape requests parent-context navigation."""
        self._back_handler = handler

    def set_zoom_handler(self, handler: Callable[[int], None] | None) -> None:
        """Call ``handler(delta)`` on every zoom request. The caller changes the detail level.

        Args:
            handler: Called with ``1`` to zoom in, ``-1`` to zoom out, or ``0`` to reset.
                None removes it. Without a handler, zoom keys do nothing.

        """
        self._zoom_handler = handler

    @property
    def content_width(self) -> int:
        """Return the widest row in cells."""
        return max((line.cell_len for line in self._lines), default=0)

    @property
    def content_height(self) -> int:
        """Return the number of rows."""
        return len(self._lines)

    @property
    def offset(self) -> tuple[int, int]:
        """Return the viewport's top-left cell as ``(column, row)``."""
        return self._offset_x, self._offset_y

    def show(
        self,
        lines: Sequence[Text],
        regions: Mapping[str, DiagramCanvasRegion],
        selected: str | None = None,
    ) -> None:
        """Replace the rows and the regions. Keep the viewport on the selected region.

        Args:
            lines: Rows to show, top to bottom.
            regions: Clickable regions keyed by item key.
            selected: Key of the region to keep visible, or None.

        Raises:
            ValueError: The selected key is not in regions.

        """
        if selected is not None and selected not in regions:
            raise ValueError(
                f"Selected region {selected!r} is not on the canvas. fix: pass a key from the regions."
            )
        self._lines = list(lines)
        self._regions = dict(regions)
        self._selected = selected
        self._clamp()
        if selected is not None:
            self.ensure_visible(selected)
        self.refresh()

    def ensure_visible(self, key: str) -> None:
        """Scroll the smallest amount that shows the whole region.

        Args:
            key: Key of a region on the canvas.

        Raises:
            ValueError: The key is not in the regions.

        """
        region = self._region(key)
        width, height = self.size.width, self.size.height
        if width > 0:
            self._offset_x = self._fit(self._offset_x, region.x, region.right, width)
        if height > 0:
            self._offset_y = self._fit(self._offset_y, region.y, region.bottom, height)
        self._clamp()
        self.refresh()

    def scroll_to(self, column: int, row: int) -> None:
        """Set the viewport origin in terminal cells."""
        if column < 0 or row < 0:
            raise ValueError("viewport coordinates must be non-negative. fix: pass zero or greater.")
        self._offset_x = column
        self._offset_y = row
        self._clamp()
        self.refresh()

    def pan(self, columns: int, rows: int) -> None:
        """Move the viewport by a number of cells. The viewport stays inside the content.

        Args:
            columns: Cells to move right. Negative moves left.
            rows: Cells to move down. Negative moves up.

        """
        self._offset_x += columns
        self._offset_y += rows
        self._clamp()
        self.refresh()

    def render(self) -> Text:
        """Return the rows inside the viewport."""
        width, height = self.size.width, self.size.height
        visible: list[Text] = []
        for row in range(self._offset_y, min(self._offset_y + height, self.content_height)):
            visible.append(self._lines[row][self._offset_x : self._offset_x + width])
        return Text("\n").join(visible)

    def on_click(self, event: events.Click) -> None:
        """Select the region under the pointer. A double click activates it."""
        key = DiagramCanvasNavigator.at(self._regions, event.x + self._offset_x, event.y + self._offset_y)
        if key is not None:
            self._notify(key, activated=event.chain >= 2)

    def on_mouse_scroll_down(self, event: events.MouseScrollDown) -> None:
        """Scroll down with the wheel. Ctrl plus the wheel zooms out."""
        event.stop()
        if event.ctrl:
            self._request_zoom(-1)
        else:
            self.pan(0, _SCROLL_STEP)

    def on_mouse_scroll_up(self, event: events.MouseScrollUp) -> None:
        """Scroll up with the wheel. Ctrl plus the wheel zooms in."""
        event.stop()
        if event.ctrl:
            self._request_zoom(1)
        else:
            self.pan(0, -_SCROLL_STEP)

    def action_zoom(self, delta: int) -> None:
        """Ask the caller to change the detail level.

        Args:
            delta: ``1`` to zoom in, ``-1`` to zoom out, or ``0`` to reset.

        """
        self._request_zoom(delta)

    def action_move(self, direction: str) -> None:
        """Move the selection to the nearest region in a direction.

        With no selection, the first region in reading order is chosen.

        Args:
            direction: One of ``left``, ``right``, ``up``, or ``down``.

        """
        if not self._regions:
            return
        if self._selected is None:
            self._post_selection(DiagramCanvasNavigator.reading_order(self._regions)[0])
            return
        neighbour = DiagramCanvasNavigator.neighbour(self._regions, self._selected, direction)
        if neighbour is not None:
            self._post_selection(neighbour)

    def action_cycle(self, step: int) -> None:
        """Select the next or previous region in reading order. The ends wrap.

        Args:
            step: ``1`` for the next region, ``-1`` for the previous one.

        """
        order = DiagramCanvasNavigator.reading_order(self._regions)
        if not order:
            return
        if self._selected not in order:
            self._post_selection(order[0])
            return
        self._post_selection(order[(order.index(self._selected) + step) % len(order)])

    def action_back(self) -> None:
        """Ask the caller to restore the parent context when one exists."""
        if self._back_handler is not None:
            self._back_handler()

    def action_activate(self) -> None:
        """Activate the selected region. The caller decides what that means."""
        if self._selected is not None:
            self._notify(self._selected, activated=True)

    def _post_selection(self, key: str) -> None:
        self._selected = key
        self._notify(key, activated=False)

    def _request_zoom(self, delta: int) -> None:
        if self._zoom_handler is not None:
            self._zoom_handler(delta)

    def _notify(self, key: str, *, activated: bool) -> None:
        self.post_message(DiagramCanvasNodeChanged(key, activated=activated))
        if self._selection_handler is not None:
            self._selection_handler(key, activated)

    def _region(self, key: str) -> DiagramCanvasRegion:
        if key not in self._regions:
            raise ValueError(f"Region {key!r} is not on the canvas. fix: pass a key from the regions.")
        return self._regions[key]

    def _clamp(self) -> None:
        width, height = self.size.width, self.size.height
        max_x = max(0, self.content_width - width) if width > 0 else 0
        max_y = max(0, self.content_height - height) if height > 0 else 0
        self._offset_x = min(max(self._offset_x, 0), max_x)
        self._offset_y = min(max(self._offset_y, 0), max_y)

    @staticmethod
    def _fit(offset: int, start: int, end: int, size: int) -> int:
        if start < offset:
            return start
        if end >= offset + size:
            return end - size + 1
        return offset
