from __future__ import annotations

from textual import events
from textual.containers import ScrollableContainer


class WorkspaceScrollContainer(ScrollableContainer):
    """Scrollable container whose mouse-wheel steps animate instead of jumping."""

    WHEEL_DURATION: float = 0.12

    def _on_mouse_scroll_down(self, event: events.MouseScrollDown) -> None:
        if self._animates_wheel(event) and self._scroll_down_for_pointer(
            animate=True, duration=self.WHEEL_DURATION
        ):
            event.stop()
            return
        super()._on_mouse_scroll_down(event)

    def _on_mouse_scroll_up(self, event: events.MouseScrollUp) -> None:
        if self._animates_wheel(event) and self._scroll_up_for_pointer(
            animate=True, duration=self.WHEEL_DURATION
        ):
            event.stop()
            return
        super()._on_mouse_scroll_up(event)

    def _animates_wheel(self, event: events.MouseEvent) -> bool:
        return not (event.ctrl or event.shift) and self.allow_vertical_scroll
