"""One headless command with the name of the extension that declared it."""

from __future__ import annotations

from dataclasses import dataclass

from brave_core_sdk.cli_command import CliCommand


@dataclass(frozen=True)
class CliCatalogEntry:
    """Pair a command with the extension that declared it.

    Attributes:
        extension_name: Name of the extension that returned the command.
        command: The declared command.

    """

    extension_name: str
    command: CliCommand
