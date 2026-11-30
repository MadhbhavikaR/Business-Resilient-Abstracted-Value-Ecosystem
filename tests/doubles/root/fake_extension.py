from collections.abc import Mapping
from typing import Any


class FakeExtension:
    """Extension stub exposing a fixed list of CLI commands."""

    def __init__(self, commands):
        self._commands = commands

    def cli_commands(self, config: Mapping[str, Any]):
        return self._commands
