"""Protocol for providers that suggest completions for a slash command."""

from __future__ import annotations

from typing import Protocol

from brave_core_sdk.completion_item import CompletionItem


class CompletionProvider(Protocol):
    """Return suggestions for the text typed after a command name.

    The TUI command center and any other front end call ``complete`` with
    the command token (for example ``/login``) and the text after it.
    """

    def complete(self, command_token: str, suffix_text: str) -> tuple[CompletionItem, ...]:
        """Return suggestions that match the typed text. Return ``()`` when none apply."""
        ...
