"""Headless CLI commands for the brave-marketplace extension."""

from __future__ import annotations

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_marketplace_services.brave_marketplace_service import MarketplaceService


class MarketplaceCliCommands:
    """Build CLI command contracts backed by one marketplace service instance."""

    def __init__(self, service: MarketplaceService) -> None:
        """Store the shared marketplace service."""
        self._service = service

    def commands(self) -> tuple[CliCommand, ...]:
        """Return all marketplace CLI commands."""
        return (
            CliCommand(
                name="marketplace:sources",
                summary="List configured marketplace index sources",
                handler=self._sources,
            ),
            CliCommand(
                name="marketplace:list",
                summary="List extensions from marketplace catalog",
                parameters=(
                    CliParameter(name="source", description="Optional source name filter"),
                    CliParameter(
                        name="refresh",
                        description="Fetch remote source before listing",
                        choices=self._service.bool_values(),
                        default=self._service.cli_default("list.refresh"),
                    ),
                ),
                handler=self._list,
            ),
            CliCommand(
                name="marketplace:pull",
                summary="Pull marketplace catalog and optionally install one extension",
                parameters=(
                    CliParameter(name="source", description="Optional source name filter"),
                    CliParameter(
                        name="refresh",
                        description="Fetch remote source before reading cache",
                        choices=self._service.bool_values(),
                        default=self._service.cli_default("pull.refresh"),
                    ),
                    CliParameter(
                        name="install",
                        description="Install one extension after pull",
                        choices=self._service.bool_values(),
                        default=self._service.cli_default("pull.install"),
                    ),
                    CliParameter(name="name", description="Extension name used when install=true"),
                ),
                handler=self._pull,
            ),
            CliCommand(
                name="marketplace:install",
                summary="Install one extension from marketplace catalog",
                parameters=(
                    CliParameter(
                        name="name",
                        description="Extension name from marketplace:list",
                        required=True,
                    ),
                    CliParameter(
                        name="refresh",
                        description="Refresh catalog before install",
                        choices=self._service.bool_values(),
                        default=self._service.cli_default("install.refresh"),
                    ),
                ),
                handler=self._install,
            ),
            CliCommand(
                name="marketplace:uninstall",
                summary="Uninstall one extension from marketplace tracking",
                parameters=(
                    CliParameter(name="name", description="Installed extension name", required=True),
                    CliParameter(
                        name="mode",
                        description="Uninstall mode",
                        choices=self._service.uninstall_modes(),
                        default=self._service.cli_default("uninstall.mode"),
                    ),
                ),
                handler=self._uninstall,
            ),
        )

    def _sources(self, _args: dict[str, str]) -> CliResult:
        try:
            rows = self._service.list_sources()
        except ValueError as error:
            return CliResult(text=str(error), exit_code=2)
        text_lines = [
            f"{row['name']}: {row['url']} (auth_provider={row['auth_provider'] or 'none'})" for row in rows
        ]
        return CliResult(
            text="\n".join(text_lines) if text_lines else "no marketplace sources configured",
            data={"sources": rows},
        )

    def _list(self, args: dict[str, str]) -> CliResult:
        try:
            refresh = self._service.resolve_bool(
                key="list.refresh",
                command_value=None,
                cli_value=args.get("refresh"),
            )
            entries = self._service.list_extensions(source=args.get("source"), refresh=refresh)
        except ValueError as error:
            return CliResult(text=str(error), exit_code=2)
        except RuntimeError as error:
            return CliResult(text=str(error), exit_code=1)
        text_lines = [f"{entry['name']} {entry['version']} - {entry['description']}" for entry in entries]
        return CliResult(
            text="\n".join(text_lines) if text_lines else "catalog contains no extensions",
            data={"extensions": entries},
        )

    def _pull(self, args: dict[str, str]) -> CliResult:
        try:
            refresh = self._service.resolve_bool(
                key="pull.refresh",
                command_value=None,
                cli_value=args.get("refresh"),
            )
            install = self._service.resolve_bool(
                key="pull.install",
                command_value=None,
                cli_value=args.get("install"),
            )
            catalog = self._service.pull_catalog(source=args.get("source"), force=refresh)
            install_result: dict[str, object] | None = None
            if install:
                extension_name = self._service.require_text(args.get("name"), "name")
                install_result = self._service.install_extension(
                    extension_name,
                    refresh=False,
                    app=None,
                )
        except ValueError as error:
            return CliResult(text=str(error), exit_code=2)
        except RuntimeError as error:
            return CliResult(text=str(error), exit_code=1)

        text = f"pulled {len(catalog['extensions'])} extension(s)"
        if install_result is not None:
            text = f"{text}; installed {install_result['name']} from {install_result['install_source']}"
        return CliResult(
            text=text,
            data={
                "catalog": catalog,
                "install": install_result,
            },
        )

    def _install(self, args: dict[str, str]) -> CliResult:
        try:
            refresh = self._service.resolve_bool(
                key="install.refresh",
                command_value=None,
                cli_value=args.get("refresh"),
            )
            result = self._service.install_extension(
                self._service.require_text(args.get("name"), "name"),
                refresh=refresh,
                app=None,
            )
        except ValueError as error:
            return CliResult(text=str(error), exit_code=2)
        except RuntimeError as error:
            return CliResult(text=str(error), exit_code=1)
        return CliResult(
            text=(f"installed {result['name']} {result['version']} from {result['install_source']}"),
            data=result,
        )

    def _uninstall(self, args: dict[str, str]) -> CliResult:
        try:
            mode = self._service.parse_uninstall_mode(args.get("mode"), "mode")
            result = self._service.uninstall_extension(
                self._service.require_text(args.get("name"), "name"),
                mode=mode,
                app=None,
            )
        except ValueError as error:
            return CliResult(text=str(error), exit_code=2)
        except RuntimeError as error:
            return CliResult(text=str(error), exit_code=1)
        return CliResult(
            text=f"uninstalled {result['name']} ({result['mode']})",
            data=result,
        )
