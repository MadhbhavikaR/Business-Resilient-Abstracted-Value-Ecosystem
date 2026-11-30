"""Handler for ``!!<command>``: run an allowed command in a live terminal and lock the command center."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from brave_terminal.brave_terminal_allowed_programs_store import TerminalAllowedProgramsStore
from brave_terminal.brave_terminal_command_runner import CommandRunner
from brave_terminal.brave_terminal_interactive_commands import (
    is_allowed,
    live_terminals_supported,
    program_name,
)
from brave_terminal.brave_terminal_output_presenter import OutputPresenter
from brave_terminal.brave_terminal_settings import TerminalSettings

if TYPE_CHECKING:
    from brave_tui_sdk.extension_sdk import TuiExtensionSdk


class BlockingCommandHandler:
    """Runs allowed ``!!`` commands in a live terminal and locks the command center until they exit.

    A program runs only when it is in ``interactive_commands`` or in the list that
    ``/terminal:allow`` writes. Any other command shows a notice and does not lock the command center.
    """

    def __init__(
        self,
        sdk: TuiExtensionSdk,
        source_extension: str,
        runner: CommandRunner,
        presenter: OutputPresenter,
        settings: TerminalSettings,
        allowed: TerminalAllowedProgramsStore,
    ) -> None:
        self._sdk = sdk
        self._source = source_extension
        self._runner = runner
        self._presenter = presenter
        self._settings = settings
        self._allowed = allowed

    def __call__(self, app: object, raw: str) -> None:
        command = raw[2:].strip()
        if not command:
            return
        refusal = self._refusal(command)
        if refusal is not None:
            self._presenter.present_refusal(command, refusal)
            return
        self._sdk.runtime.set_command_center_text("")
        self._sdk.runtime.set_command_center_read_only(True)
        self._sdk.runtime.spawn(
            "terminal-blocking",
            self._source,
            lambda emit: self._run_live(command),
        )

    def _refusal(self, command: str) -> str | None:
        if not live_terminals_supported():
            return "Live terminals need Linux or macOS. Use !<command> to run the command captured."
        program = program_name(command)
        if program is None:
            return "Could not read the program name. Check the quotes in the command."
        allowed = (*self._settings.interactive_commands, *self._allowed.names())
        if not is_allowed(command, allowed):
            return (
                f"'{program}' is not allowed for !!. "
                f"Run /terminal:allow {program}, then run !!{command} again."
            )
        return None

    async def _run_live(self, command: str) -> None:
        # Imported here: pty_session needs POSIX modules, and live_terminals_supported is False on Windows.
        from brave_terminal.brave_terminal_pty_session import PtySession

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
