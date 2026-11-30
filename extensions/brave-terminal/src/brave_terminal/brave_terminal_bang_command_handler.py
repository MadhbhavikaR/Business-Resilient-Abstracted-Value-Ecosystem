"""Handler for ``!<command>``: replace the command-center text with the output."""

from __future__ import annotations

from typing import TYPE_CHECKING

from brave_terminal.brave_terminal_command_runner import CommandRunner
from brave_terminal.brave_terminal_inline_text import inline_text
from brave_terminal.brave_terminal_output_presenter import INLINE_ACCENT, OutputPresenter
from brave_terminal.brave_terminal_settings import TerminalSettings

if TYPE_CHECKING:
    from brave_tui_sdk.extension_sdk import TuiExtensionSdk
    from brave_terminal.brave_terminal_output_channel import TerminalOutputChannel


class BangCommandHandler:
    """Runs the command, replaces the input text, and publishes to the bus."""

    def __init__(
        self,
        sdk: TuiExtensionSdk,
        source_extension: str,
        runner: CommandRunner,
        channel: TerminalOutputChannel,
        presenter: OutputPresenter,
        settings: TerminalSettings,
    ) -> None:
        self._sdk = sdk
        self._source = source_extension
        self._runner = runner
        self._channel = channel
        self._presenter = presenter
        self._settings = settings

    def __call__(self, app: object, raw: str) -> None:
        command = raw[1:].strip()
        if not command:
            return
        self._sdk.runtime.spawn(
            "terminal-bang",
            self._source,
            lambda emit: self._execute(command),
        )

    def expand_inline(self, app: object, raw: str, index: int) -> None:
        """Replace ``!<command>`` inside ``raw`` with the output, keeping the text before it."""
        command = raw[index + 1 :].strip()
        if not command:
            return
        head = raw[:index]
        self._sdk.runtime.spawn(
            "terminal-bang",
            self._source,
            lambda emit: self._execute(command, head),
        )

    async def _execute(self, command: str, head: str = "") -> None:
        timeout = self._settings.block_timeout_seconds
        result = await self._runner.run(command, timeout)
        if result.timed_out:
            text = f"timed out after {timeout:g}s"
        else:
            text = inline_text(result.output)
        self._sdk.runtime.set_command_center_text(head + text)
        self._channel.publish(text)
        if self._settings.show_bang_in_terminal:
            self._presenter.present(command, result, timeout, accent=INLINE_ACCENT)
