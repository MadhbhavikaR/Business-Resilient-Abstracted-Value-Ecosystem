"""One command offered by a started extension."""

from __future__ import annotations

from dataclasses import dataclass

from brave_core_sdk import CliCommand


@dataclass(frozen=True)
class CatalogEntry:
    """Pair a command with the extension that declared it.

    Attributes:
        extension_name: Name of the extension that returned the command.
        command: The declared command.
    """

    extension_name: str
    command: CliCommand
