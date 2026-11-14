"""Protocol for asking a person for a missing workflow input."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol


class WorkflowInputPrompter(Protocol):
    """Return the answer for one missing input.

    Implementations return the raw text. The resolver converts it to the declared type.
    """

    def ask(self, name: str, spec: Mapping[str, Any]) -> str:
        """Ask for one input.

        Args:
            name: Input name from the workflow ``brave.inputSchema``.
            spec: The property schema for that input, including ``description`` and ``enum``.

        Returns:
            The raw answer text.

        """
        ...
