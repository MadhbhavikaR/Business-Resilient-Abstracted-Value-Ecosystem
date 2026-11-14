"""Slash-command front end: parse ``/name key=value`` into the same inputs as the CLI."""

from __future__ import annotations

import shlex

from brave.exec_cli.command_catalog import CommandCatalog
from brave_core_sdk import CliResult


class SlashCommandAdapter:
    """Run a catalog command from a slash line such as ``/contracts:get contract_id=c-1``.

    The adapter only translates syntax. Validation, defaults, and the handler
    are the same ones the argparse CLI uses.
    """

    def __init__(self, catalog: CommandCatalog) -> None:
        self._catalog = catalog

    @staticmethod
    def parse(line: str) -> tuple[str, dict[str, str]]:
        """Split a slash line into the command name and its ``key=value`` inputs.

        Raises:
            ValueError: When the line is not a slash command or a token is not ``key=value``.
        """
        text = line.strip()
        if not text.startswith("/"):
            raise ValueError(f"slash command must start with '/': {line!r}. fix: write /<name> key=value")
        try:
            tokens = shlex.split(text[1:])
        except ValueError as error:
            raise ValueError(f"cannot parse slash command {line!r}: {error}") from error
        if not tokens:
            raise ValueError("empty slash command. fix: write /<name> key=value")
        name, raw_inputs = tokens[0], tokens[1:]
        inputs: dict[str, str] = {}
        for token in raw_inputs:
            key, separator, value = token.partition("=")
            if not separator or not key:
                raise ValueError(
                    f"expected key=value, got {token!r} in /{name}. fix: write /{name} key=value"
                )
            if key in inputs:
                raise ValueError(f"input {key!r} given twice in /{name}. fix: give it once")
            inputs[key] = value
        return name, inputs

    def execute(self, line: str) -> CliResult:
        """Parse the line, look up the command, and run it.

        Raises:
            ValueError: When the syntax, command name, or inputs are invalid.
        """
        name, inputs = self.parse(line)
        return self._catalog.get(name).command.invoke(inputs)
