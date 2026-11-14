from textual.app import App

from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_markdown_editor_screen import (
    MarkdownEditorScreen,
)


class _EditorHost(App[None]):
    def __init__(self, screen: MarkdownEditorScreen) -> None:
        super().__init__()
        self._screen = screen
        self.result: object = "unset"

    async def on_mount(self) -> None:
        await self.mount(self._screen)
        self._screen.focus()

    def dismiss_workspace_activity(self, _panel: object, result: object = None) -> None:
        self.result = result
