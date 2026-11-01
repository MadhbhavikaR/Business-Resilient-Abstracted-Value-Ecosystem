"""CLI-first contract metadata for BRAVE SDK extensions."""

from __future__ import annotations

from dataclasses import dataclass

from brave_sdk.core.extensions.cli_invocation import CliInvocation


@dataclass(frozen=True)
class CliExtensionContract:
    """Declare how BRAVE should expose an extension on the command line.

    Extensions can run in one of two modes:
    - ``cli-first``: regular command execution flow.
    - ``interactive``: long-lived interactive shell experience.
    """

    extension_name: str
    strategy: str
    invocations: tuple[CliInvocation, ...]

    def __post_init__(self) -> None:
        """Validate CLI contract field values.

        Raises:
            ValueError: If extension name, strategy, or invocations are invalid.
            TypeError: If invocations contains non-``CliInvocation`` values.

        """
        if not isinstance(self.extension_name, str) or not self.extension_name.strip():
            raise ValueError("extension_name must be a non-empty string")
        if self.strategy not in {"cli-first", "interactive"}:
            raise ValueError("strategy must be one of: cli-first, interactive")
        if not isinstance(self.invocations, tuple) or not self.invocations:
            raise ValueError("invocations must contain at least one invocation")
        for invocation in self.invocations:
            if not isinstance(invocation, CliInvocation):
                raise TypeError("invocations must contain CliInvocation values")
