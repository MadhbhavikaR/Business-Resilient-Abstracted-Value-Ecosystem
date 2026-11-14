"""Completion provider for a literal keyword at a fixed argument position."""

from __future__ import annotations

from dataclasses import dataclass

from brave_core_sdk.completion_item import CompletionItem


@dataclass(frozen=True)
class LiteralArgumentCompletionProvider:
    """Suggest fixed keywords, for example ``confirm``, at one argument position.

    Attributes:
        command_token: Slash form of the command, for example ``/reload``.
        position: Count of whitespace-separated tokens that come before the keyword.
        literals: Keywords to suggest, in display order.
        description: Text shown next to each suggestion.

    """

    command_token: str
    position: int
    literals: tuple[str, ...]
    description: str

    def complete(self, command_token: str, suffix_text: str) -> tuple[CompletionItem, ...]:
        """Return the literal completion when the command token matches."""
        if command_token != self.command_token:
            return ()
        tokens = suffix_text.split()
        ends_with_space = not suffix_text or suffix_text[-1].isspace()
        prior, typed = (tokens, "") if ends_with_space else (tokens[:-1], tokens[-1])
        if len(prior) != self.position:
            return ()
        return tuple(
            CompletionItem(value=" ".join([*prior, literal]), description=self.description)
            for literal in self.literals
            if literal.casefold().startswith(typed.casefold())
        )
