"""Entry point for the brave-mcp extension."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from brave_core_sdk import CLI_CATALOG_SERVICE, CliCatalogService, CliCommand, ExtensionContract

from brave_mcp.brave_mcp_cli_commands import BraveMcpCliCommands


class BraveMcpExtension(ExtensionContract):
    """Expose the headless commands of the started extensions as MCP tools."""

    def __init__(self) -> None:
        """Register the extension under its manifest name."""
        super().__init__(name="brave-mcp", version="0.1.0")
        self._catalog: CliCatalogService | None = None

    def provide_services(self, context: object) -> dict[str, object]:
        """Bind the ``cli.catalog`` service that the engine registers.

        Raises:
            TypeError: When the service is not a ``CliCatalogService``.
        """
        services: Any = getattr(context, "services", None) or {}
        catalog = services.get(CLI_CATALOG_SERVICE)
        if not isinstance(catalog, CliCatalogService):
            raise TypeError(
                f"brave-mcp needs the {CLI_CATALOG_SERVICE!r} service, got {type(catalog).__name__}. "
                f"fix: start brave-mcp with the BRAVE engine that registers {CLI_CATALOG_SERVICE!r}"
            )
        self._catalog = catalog
        return {}

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        """Expose the headless ``mcp:serve`` and ``mcp:tools`` commands."""
        return BraveMcpCliCommands(self._require_catalog).commands()

    def _require_catalog(self) -> CliCatalogService:
        if self._catalog is None:
            raise RuntimeError(
                "brave-mcp has no cli.catalog service yet. fix: run the command through brave exec"
            )
        return self._catalog
