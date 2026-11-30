"""Index of headless commands declared by started extensions."""

from __future__ import annotations

from collections.abc import Mapping

from brave.core.config.models import Config
from brave.exec_cli.catalog_entry import CatalogEntry
from brave_core_sdk import ExtensionContract


class CommandCatalog:
    """Look up commands by name. Each name must belong to exactly one extension."""

    def __init__(self, entries: list[CatalogEntry]) -> None:
        self._entries: dict[str, CatalogEntry] = {}
        for entry in entries:
            name = entry.command.name
            if name in self._entries:
                owner = self._entries[name].extension_name
                raise ValueError(
                    f"command {name!r} is declared by both {owner!r} and "
                    f"{entry.extension_name!r}. fix: rename one of the commands"
                )
            self._entries[name] = entry

    @classmethod
    def build(cls, extensions: Mapping[str, ExtensionContract], config: Config) -> CommandCatalog:
        """Collect ``cli_commands(section)`` from every started extension.

        Each extension receives its own ``extensions.<name>`` config section.
        """
        entries: list[CatalogEntry] = []
        for extension_name, extension in extensions.items():
            section = config.section(f"extensions.{extension_name}")
            for command in extension.cli_commands(section):
                entries.append(CatalogEntry(extension_name=extension_name, command=command))
        return cls(entries)

    def entries(self) -> list[CatalogEntry]:
        """All entries sorted by command name."""
        return [self._entries[name] for name in sorted(self._entries)]

    def get(self, name: str) -> CatalogEntry:
        """Return the entry for ``name``.

        Raises:
            ValueError: When no started extension declares ``name``.
        """
        entry = self._entries.get(name)
        if entry is None:
            known = ", ".join(sorted(self._entries)) or "none"
            raise ValueError(
                f"unknown command: {name!r}. available: {known}. "
                f"fix: run 'brave exec --list' to see every command"
            )
        return entry
