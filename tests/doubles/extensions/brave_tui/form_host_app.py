from textual.app import App


class _FormHostApp(App[None]):
    def __init__(self) -> None:
        super().__init__()
        self.result: dict[str, object] | None = None
        self._on_done = None

    def open_panel(self, panel: object, on_done: object) -> None:
        self._on_done = on_done
        self.mount(panel)

    def dismiss_workspace_activity(self, _panel: object, result: object = None) -> None:
        if self._on_done is not None:
            self._on_done(result)
