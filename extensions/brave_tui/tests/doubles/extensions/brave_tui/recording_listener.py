from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp


class _RecordingListener:
    def __init__(self, app: TuiApp) -> None:
        self._app = app
        self.saved: list[dict[str, object]] | None = None

    def attach(self, _surface: object) -> None:
        return None

    def output_changed(self) -> None:
        return None

    def autosave(self) -> None:
        self.saved = self._app.snapshot_bottom_panel()
