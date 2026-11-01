"""CLI invocation metadata for BRAVE SDK extensions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CliInvocation:
    """Describe one concrete command a user can run for an extension.

    Think of this as one command card shown to users or tooling:
    the exact shell command plus a short summary of what it does.
    """

    command: str
    summary: str

    def __post_init__(self) -> None:
        """Validate invocation metadata.

        Raises:
            ValueError: If ``command`` or ``summary`` is empty.

        """
        if not isinstance(self.command, str) or not self.command.strip():
            raise ValueError("command must be a non-empty string")
        if not isinstance(self.summary, str) or not self.summary.strip():
            raise ValueError("summary must be a non-empty string")
