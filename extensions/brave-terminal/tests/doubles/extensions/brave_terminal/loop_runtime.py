from __future__ import annotations

import asyncio

from collections.abc import Callable

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp


class LoopRuntime:
    def __init__(self, app: TuiApp) -> None:
        self._app = app

    def spawn(self, name: str, source: str, worker: object, *, persistent: bool = False) -> None:
        asyncio.get_running_loop().create_task(worker(lambda *_args, **_kw: None))

    def set_command_center_text(self, text: str) -> None:
        self._app.set_command_center_text(text)

    def set_command_center_read_only(self, read_only: bool) -> None:
        self._app.set_command_center_read_only(read_only)

    def start_live_terminal(self, session: object, on_exit: Callable[[], None]) -> None:
        async def watch_until_exit() -> None:
            while session.is_running:
                await asyncio.sleep(0.02)
            on_exit()

        asyncio.get_running_loop().create_task(watch_until_exit())

    def append_bottom_panel(self, **_block: object) -> None:
        return None
