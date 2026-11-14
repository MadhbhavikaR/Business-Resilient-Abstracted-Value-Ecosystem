from brave_core_sdk import CliCommand


class CommandsExtension:
    def __init__(self, commands: tuple[CliCommand, ...]) -> None:
        self._commands = commands

    def cli_commands(self) -> tuple[CliCommand, ...]:
        return self._commands
