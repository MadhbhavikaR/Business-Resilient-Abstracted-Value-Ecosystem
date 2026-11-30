"""BRAVE foundational terminal extension: ``!`` and ``!!`` command-center shell bridge."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import logging
import os

from brave_core_sdk import CliCommand, ExtensionContract, default_session_state_registry

from brave_terminal.brave_terminal_allow_commands import TerminalAllowCommands
from brave_terminal.brave_terminal_allowed_programs_store import TerminalAllowedProgramsStore
from brave_terminal.brave_terminal_bang_command_handler import BangCommandHandler
from brave_terminal.brave_terminal_blocking_command_handler import BlockingCommandHandler
from brave_terminal.brave_terminal_command_runner import CommandRunner
from brave_terminal.brave_terminal_output_file_store import OutputFileStore
from brave_terminal.brave_terminal_output_presenter import OutputPresenter
from brave_terminal.brave_terminal_purge_scheduler import TtlPurgeScheduler
from brave_terminal.brave_terminal_shell_completer import ShellCompleter
from brave_terminal.brave_terminal_shell_session import ShellSession
from brave_terminal.brave_terminal_shell_session_state_provider import ShellSessionStateProvider
from brave_terminal.brave_terminal_cli_commands import TerminalCliCommands
from brave_terminal.brave_terminal_output_channel import TerminalOutputChannel
from brave_terminal.brave_terminal_settings import TerminalSettings
from brave_terminal.brave_terminal_ttl_purge_worker import TtlPurgeWorker

_LOGGER = logging.getLogger("brave.terminal")
_ALLOWED_PROGRAMS_FILE = "terminal-interactive-commands.json"


def _brave_home() -> Path:
    return Path(os.environ.get("BRAVE_HOME", "~/.brave")).expanduser()


class TerminalExtension(ExtensionContract):
    """Routes ``!`` and ``!!`` command-center input to a shell runner."""

    def __init__(self) -> None:
        super().__init__(
            name="brave-terminal",
            version="1.0",
            capabilities=("terminal.shell", "terminal.output"),
        )
        self._settings = TerminalSettings()

    def on_initialize(self, config=None) -> None:
        self._settings = TerminalSettings.from_config(dict(config or {}))

    def provide_services(self, context) -> dict[str, object]:
        """Register ``!`` and ``!!`` while the TUI is still unstarted.

        The engine calls ``run`` only after the TUI loop exits, so prefixes
        must be registered here. Activation order follows the ``brave_tui``
        dependency, so ``tui.sdk`` is already in ``context.services``.
        """
        services = context.services
        if services is None or "tui.sdk" not in services:
            _LOGGER.warning("terminal extension needs tui.sdk; shell input is disabled.")
            return {}

        sdk = services.get("tui.sdk")
        session = ShellSession() if self._settings.persist_shell_state else None
        runner = CommandRunner(self._settings.shell, session=session, colour=self._settings.colour_output)
        channel = TerminalOutputChannel(context.bus, self._settings.ttl_seconds)
        files = OutputFileStore(self._settings.output_file_ttl_seconds)
        presenter = OutputPresenter(sdk, files, self._settings)
        purge = TtlPurgeScheduler(sdk, self.name, TtlPurgeWorker(channel, files).run)
        bang = BangCommandHandler(sdk, self.name, runner, channel, presenter, self._settings)
        sdk.runtime.register_input_prefix("!", purge.guard(bang))
        allowed = TerminalAllowedProgramsStore(_brave_home() / _ALLOWED_PROGRAMS_FILE)
        sdk.runtime.register_input_prefix(
            "!!",
            purge.guard(BlockingCommandHandler(sdk, self.name, runner, presenter, self._settings, allowed)),
        )
        TerminalAllowCommands(allowed, self._settings).register(sdk)
        sdk.runtime.register_inline_prefix("!", purge.guard(bang.expand_inline))
        if session is not None:
            completer = ShellCompleter(session)
            sdk.runtime.register_prefix_completer(
                "!",
                lambda raw: [(f"!{value}", desc) for value, desc in completer.complete(raw[1:])],
            )
        default_session_state_registry().register(ShellSessionStateProvider(session))
        return {}

    def run(self, context):
        return []

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        runner = CommandRunner(self._settings.shell)
        return TerminalCliCommands(runner, self._settings.block_timeout_seconds).commands()
