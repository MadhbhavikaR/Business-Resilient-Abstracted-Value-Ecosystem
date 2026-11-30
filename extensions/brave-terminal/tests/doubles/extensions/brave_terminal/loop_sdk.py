from __future__ import annotations

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from doubles.extensions.brave_terminal.loop_runtime import LoopRuntime


class LoopSdk:
    def __init__(self, app: TuiApp) -> None:
        self.runtime = LoopRuntime(app)
