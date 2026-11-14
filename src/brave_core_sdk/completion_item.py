"""One suggestion that a completion provider returns."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompletionItem:
    """Suggest one completion for the text after a command name.

    Attributes:
        value: Full text after the command name, for example ``--track ui``.
        description: One line shown next to the suggestion.

    """

    value: str
    description: str

    def __post_init__(self) -> None:
        """Validate the completion value."""
        if not self.value.strip():
            raise ValueError("CompletionItem value must not be empty")
        if not self.description.strip():
            raise ValueError(f"CompletionItem {self.value!r} needs a description")
