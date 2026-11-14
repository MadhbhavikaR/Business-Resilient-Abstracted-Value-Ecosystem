"""Terminal prompter that reads a missing workflow input with ``input()``."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class TerminalWorkflowInputPrompter:
    """Ask on the terminal. Use only when stdin is a TTY."""

    def ask(self, name: str, spec: Mapping[str, Any]) -> str:
        """Print the question and read one line.

        Args:
            name: Input name.
            spec: Property schema. ``description``, ``enum``, and ``default`` shape the prompt.

        Returns:
            The entered text. Empty when the person presses Enter.

        """
        hint = f" ({spec['description']})" if spec.get("description") else ""
        choices = f" [{'/'.join(str(item) for item in spec['enum'])}]" if spec.get("enum") else ""
        return input(f"{name}{hint}{choices}: ")
