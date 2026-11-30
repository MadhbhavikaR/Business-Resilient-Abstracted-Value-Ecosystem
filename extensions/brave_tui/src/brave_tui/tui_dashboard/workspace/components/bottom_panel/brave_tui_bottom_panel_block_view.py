"""One output box in the bottom panel, with a copy control above it."""

from __future__ import annotations

import io

from rich.console import Console, RenderableType
from textual import events
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.message import Message
from textual.selection import Selection
from textual.widgets import Static

from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_copy_button import (
    BottomPanelCopyButton,
)


class BottomPanelBox(Static):
    """Output box. A click asks the bottom panel to expand or collapse this box.

    A press that drags to select text does not count as a click.
    Textual only extracts selected text from Text or Content visuals, so this box
    renders its Rich renderable to plain text for selection.
    """

    class ToggleRequested(Message):
        """Raised when the user clicks the output box."""

        def __init__(self, index: int) -> None:
            super().__init__()
            self.index = index

    def __init__(self, renderable: RenderableType, index: int, classes: str) -> None:
        super().__init__(renderable, classes=classes)
        self._rich_renderable = renderable
        self._index = index
        self._press_at: tuple[int, int] | None = None

    def set_index(self, index: int) -> None:
        self._index = index

    def set_renderable(self, renderable: RenderableType) -> None:
        self._rich_renderable = renderable
        self.update(renderable)

    def on_mouse_down(self, event: events.MouseDown) -> None:
        self._press_at = (event.screen_x, event.screen_y)

    def on_click(self, event: events.Click) -> None:
        if self._press_at != (event.screen_x, event.screen_y):
            return
        self.post_message(self.ToggleRequested(self._index))

    def get_selection(self, selection: Selection) -> tuple[str, str] | None:
        console = Console(
            width=max(self.size.width, 1),
            file=io.StringIO(),
            color_system=None,
            force_terminal=False,
        )
        with console.capture() as capture:
            console.print(self._rich_renderable, end="")
        return selection.extract(capture.get()), "\n"


class BottomPanelBlockView(Vertical):
    """Renders one block. Its copy control copies the whole block as plain text."""

    def __init__(self, block: BottomPanelBlock, expanded: bool, index: int) -> None:
        super().__init__(classes="bottom-panel-block")
        self._block = block
        self._expanded = expanded
        self._index = index

    def compose(self) -> ComposeResult:
        yield BottomPanelCopyButton(self._block.plain_text())
        yield BottomPanelBox(
            self._block.render(self._expanded),
            self._index,
            classes="bottom-panel-box",
        )

    def set_index(self, index: int) -> None:
        self._index = index
        for box in self.query(BottomPanelBox):
            box.set_index(index)

    def show_block(self, block: BottomPanelBlock, expanded: bool) -> None:
        """Update this box in place. Used for streamed and toggled output.

        State is stored first, so a view that has not composed yet renders the new state.
        """
        self._block = block
        self._expanded = expanded
        for button in self.query(BottomPanelCopyButton):
            button.set_text(block.plain_text())
        for box in self.query(BottomPanelBox):
            box.set_renderable(block.render(expanded))
