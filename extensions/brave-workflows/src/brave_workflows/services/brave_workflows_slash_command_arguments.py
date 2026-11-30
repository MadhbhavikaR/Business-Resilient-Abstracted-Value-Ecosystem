"""Turns slash-command tokens into workflow inputs."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any


class WorkflowsSlashCommandArguments:
    """Parses ``key=value`` tokens. A value that is valid JSON keeps its JSON type."""

    @staticmethod
    def parse(tokens: Sequence[str]) -> dict[str, Any]:
        """Return the workflow inputs that the tokens describe.

        Raises:
            ValueError: If a token has no key or no ``=`` sign.
        """
        inputs: dict[str, Any] = {}
        for token in tokens:
            key, separator, raw = token.partition("=")
            key = key.strip()
            if not separator or not key:
                raise ValueError(
                    f"argument '{token}' must use key=value. fix: pass inputs such as name=value"
                )
            try:
                inputs[key] = json.loads(raw)
            except json.JSONDecodeError:
                inputs[key] = raw
        return inputs
