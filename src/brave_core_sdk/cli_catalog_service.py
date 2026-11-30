"""Service that lists every headless command of the started extensions."""

from __future__ import annotations

from collections.abc import Callable

from brave_core_sdk.cli_catalog_entry import CliCatalogEntry

CLI_CATALOG_SERVICE = "cli.catalog"


class CliCatalogService:
    """Expose the command catalog to extensions through the service registry.

    The engine supplies ``provider``. It builds the catalog from the extensions
    that have started, so the list reflects the running engine. Each call to
    :meth:`entries` runs ``provider`` again.

    Args:
        provider: Callable that returns the current catalog entries.

    """

    def __init__(self, provider: Callable[[], list[CliCatalogEntry]]) -> None:
        """Store the provider that builds the catalog."""
        self._provider = provider

    def entries(self) -> list[CliCatalogEntry]:
        """Return every command offered by the started extensions."""
        return self._provider()
