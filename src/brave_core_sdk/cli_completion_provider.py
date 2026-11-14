"""Completion provider that derives suggestions from declared CLI commands."""

from __future__ import annotations

from dataclasses import dataclass

from brave_core_sdk.cli_command import CliCommand
from brave_core_sdk.cli_parameter import CliParameter
from brave_core_sdk.completion_item import CompletionItem


@dataclass(frozen=True)
class CliCompletionProvider:
    """Suggest option flags and allowed choices from ``CliCommand`` declarations.

    The provider follows the same syntax as ``brave exec``. Options use
    ``--name-with-dashes``. Positional inputs fill in declaration order.

    Attributes:
        commands: Commands whose parameters drive the suggestions.

    """

    commands: tuple[CliCommand, ...]

    def complete(self, command_token: str, suffix_text: str) -> tuple[CompletionItem, ...]:
        """Return completion items for the command token."""
        command = self._find(command_token)
        if command is None:
            return ()
        tokens = suffix_text.split()
        ends_with_space = not suffix_text or suffix_text[-1].isspace()
        prior, typed = (tokens, "") if ends_with_space or not tokens else (tokens[:-1], tokens[-1])

        options = {self._flag(p): p for p in command.parameters if not p.positional}
        positionals = [p for p in command.parameters if p.positional]
        pending, positional_count = self._scan(prior, options)

        if pending is not None:
            candidates = self._values(pending)
        elif typed.startswith("--"):
            candidates = [(flag, p.description) for flag, p in options.items()]
        else:
            index = positional_count
            if index < len(positionals) and positionals[index].choices:
                candidates = self._values(positionals[index])
            else:
                candidates = [(flag, p.description) for flag, p in options.items()]

        return tuple(
            CompletionItem(
                value=" ".join([*prior, value]),
                description=description,
            )
            for value, description in candidates
            if value.casefold().startswith(typed.casefold())
        )

    def _find(self, command_token: str) -> CliCommand | None:
        name = command_token.removeprefix("/")
        return next((command for command in self.commands if command.name == name), None)

    @staticmethod
    def _scan(
        prior: list[str],
        options: dict[str, CliParameter],
    ) -> tuple[CliParameter | None, int]:
        """Return the option still waiting for a value, and the positionals already filled."""
        positional_count = 0
        index = 0
        while index < len(prior):
            token = prior[index]
            if token in options:
                if index == len(prior) - 1:
                    return options[token], positional_count
                index += 2
                continue
            if not token.startswith("--"):
                positional_count += 1
            index += 1
        return None, positional_count

    @staticmethod
    def _values(parameter: CliParameter) -> list[tuple[str, str]]:
        if parameter.choices is None:
            return []
        return [(choice, parameter.description) for choice in parameter.choices]

    @staticmethod
    def _flag(parameter: CliParameter) -> str:
        return "--" + parameter.name.replace("_", "-")
