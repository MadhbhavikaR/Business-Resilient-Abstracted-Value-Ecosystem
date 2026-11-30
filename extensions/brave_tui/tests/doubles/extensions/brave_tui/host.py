from textual.app import App, ComposeResult
from textual.widgets import Static

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget


class _Host(App[None]):
    def compose(self) -> ComposeResult:
        yield WorkspaceWidget(Static("", id="command-center-stub"))
