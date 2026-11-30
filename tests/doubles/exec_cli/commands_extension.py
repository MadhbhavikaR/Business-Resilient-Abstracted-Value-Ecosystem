from collections.abc import Mapping
from typing import Any

from brave_core_sdk import CliCommand


class CommandsExtension:
    def __init__(self, commands: tuple[CliCommand, ...]) -> None:
        self._commands = commands

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        return self._commands
