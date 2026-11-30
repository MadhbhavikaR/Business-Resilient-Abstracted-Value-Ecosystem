from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime


class RunReloadApp:
    def __init__(self, runtime: TuiRuntime) -> None:
        self._runtime = runtime
        self.run_called = False

    def run(self) -> None:
        self.run_called = True
        self._runtime._restart_requested = True
