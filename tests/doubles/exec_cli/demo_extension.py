from brave_core_sdk import CliCommand, ExtensionContract


class DemoExtension(ExtensionContract):
    def __init__(self, commands: tuple[CliCommand, ...]) -> None:
        super().__init__(name="demo", version="1.0.0")
        self._commands = commands

    def cli_commands(self) -> tuple[CliCommand, ...]:
        return self._commands
