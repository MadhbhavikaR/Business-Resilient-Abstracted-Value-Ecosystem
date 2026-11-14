class FakeExtension:
    """Extension stub exposing a fixed list of CLI commands."""

    def __init__(self, commands):
        self._commands = commands

    def cli_commands(self):
        return self._commands
