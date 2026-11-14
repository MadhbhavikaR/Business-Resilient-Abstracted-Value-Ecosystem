"""Handler for ``!!<command>``: run in the terminal window and lock the command center."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from terminal.terminal_command_runner import CommandRunner
from terminal.terminal_interactive_commands import is_interactive
from terminal.terminal_output_presenter import BLOCKING_ACCENT, OutputPresenter
from terminal.terminal_settings import TerminalSettings

if TYPE_CHECKING:
    from brave_tui_sdk.extension_sdk import TuiExtensionSdk


class BlockingCommandHandler:
    """Runs ``!!`` commands and locks the command center until they finish.

    Commands named in ``interactive_commands`` run in a live terminal with no timeout.
    All other commands are captured and show a boxed transcript after they exit or time out.
    """

    def __init__(
        self,
        sdk: TuiExtensionSdk,
        source_extension: str,
        runner: CommandRunner,
        presenter: OutputPresenter,
        settings: TerminalSettings,
    ) -> None:
        self._sdk = sdk
        self._source = source_extension
        self._runner = runner
        self._presenter = presenter
        self._settings = settings

    def __call__(self, app: object, raw: str) -> None:
        command = raw[2:].strip()
        if not command:
            return
        self._sdk.runtime.set_command_center_text("")
        self._sdk.runtime.set_command_center_read_only(True)
        self._sdk.runtime.spawn(
            "terminal-blocking",
            self._source,
            lambda emit: self._execute(command),
        )

    async def _execute(self, command: str) -> None:
        if is_interactive(command, self._settings.interactive_commands):
            await self._run_live(command)
            return
        timeout = self._settings.block_timeout_seconds
        try:
            result = await self._runner.run(command, timeout)
        finally:
            self._sdk.runtime.set_command_center_read_only(False)
        self._presenter.present(command, result, timeout, accent=BLOCKING_ACCENT)

    async def _run_live(self, command: str) -> None:
        # Imported here: pty_session needs POSIX modules, and is_interactive is False on Windows.
        from terminal.terminal_pty_session import PtySession

        try:
            session = PtySession(self._runner.shell_argv(command))
        except OSError as error:
            self._sdk.runtime.set_command_center_read_only(False)
            self._presenter.present_start_failure(command, str(error))
            return
        finished: asyncio.Future[None] = asyncio.get_running_loop().create_future()

        def on_exit() -> None:
            if not finished.done():
                finished.set_result(None)

        try:
            self._sdk.runtime.start_live_terminal(session, on_exit=on_exit)
            await finished
        finally:
            await asyncio.to_thread(session.stop)
            self._sdk.runtime.set_command_center_read_only(False)
