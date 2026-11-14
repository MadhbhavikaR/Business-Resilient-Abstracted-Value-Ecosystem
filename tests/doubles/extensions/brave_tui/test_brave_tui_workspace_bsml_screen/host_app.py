from textual.app import App, ComposeResult

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_bsml_screen import (
    BraveTuiWorkspaceBsmlScreen,
)


class _HostApp(App[None]):
    """Host app that mounts one workspace BSML screen."""

    def __init__(self, panel: BraveTuiWorkspaceBsmlScreen) -> None:
        super().__init__()
        self._panel = panel

    def compose(self) -> ComposeResult:
        yield self._panel
