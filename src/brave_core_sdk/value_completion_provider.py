"""Completion provider for a command whose first argument is a dynamic value set."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from brave_core_sdk.completion_item import CompletionItem


@dataclass(frozen=True)
class ValueCompletionProvider:
    """Suggest values for the first argument of one command.

    Attributes:
        command_token: Slash form of the command, for example ``/login``.
        values: Returns the current candidate values when a suggestion is needed.
        description: Text shown next to each suggestion.

    """

    command_token: str
    values: Callable[[], Iterable[str]]
    description: str

    def complete(self, command_token: str, suffix_text: str) -> tuple[CompletionItem, ...]:
        """Return the value completions when the command token matches."""
        if command_token != self.command_token:
            return ()
        if " " in suffix_text.strip():
            return ()
        typed = suffix_text.strip().casefold()
        return tuple(
            CompletionItem(value=value, description=self.description)
            for value in self.values()
            if not typed or value.casefold().startswith(typed)
        )
