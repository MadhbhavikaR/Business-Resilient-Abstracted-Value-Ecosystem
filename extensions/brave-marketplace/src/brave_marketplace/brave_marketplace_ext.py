"""Entry point for the brave-marketplace extension."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pathlib import Path

from brave_core_sdk import CliCommand, ExtensionContract

from brave_marketplace.brave_marketplace_arg_parser import parse_name_value_arguments
from brave_marketplace.brave_marketplace_catalog_screen import MarketplaceCatalogScreen
from brave_marketplace.brave_marketplace_cli_commands import MarketplaceCliCommands
from brave_marketplace.brave_marketplace_tui_completion_provider import MarketplaceCompletionProvider
from brave_marketplace_services.brave_marketplace_service import MarketplaceService


class BraveMarketplaceExtension(ExtensionContract):
    """Marketplace manager with CLI, slash commands, and workflow capabilities."""

    def __init__(self) -> None:
        """Register the extension under its manifest name."""
        super().__init__(
            name="brave-marketplace",
            version="1.0.0",
            capabilities=(
                "brave_marketplace.catalog.pull",
                "brave_marketplace.extension.install",
                "brave_marketplace.extension.uninstall",
            ),
        )
        self._service = MarketplaceService()
        self._sdk: Any | None = None
        self._root: Path | None = None
        self._commands_registered = False
        self._completion_registered = False

    def on_initialize(self, config: object | None = None) -> None:
        """Load extension settings."""

        payload = dict(config or {})
        self._service.on_initialize(payload)

    def provide_services(self, context: object) -> dict[str, object]:
        """Bind optional services and register slash commands for TUI mode."""

        services = getattr(context, "services", None) if context is not None else None
        self._root = getattr(context, "root", None) if context is not None else None
        self._service.bind_services(services)
        sdk = self._resolve_tui_sdk(services)
        if sdk is not None:
            self._sdk = sdk
            self._register_tui_commands()
            self._register_completion_provider()
        return {
            "brave_marketplace.catalog.pull": self._capability_pull,
            "brave_marketplace.extension.install": self._capability_install,
            "brave_marketplace.extension.uninstall": self._capability_uninstall,
        }

    def run(self, context: object) -> list[object]:
        """No runtime outputs are emitted by this extension."""

        del context
        return []

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        """Expose headless marketplace commands."""

        return MarketplaceCliCommands(self._service).commands()

    def _register_tui_commands(self) -> None:
        if self._commands_registered or self._sdk is None:
            return
        self._sdk.commands.register(
            "/marketplace:sources",
            description="List configured marketplace source URLs",
            handler=lambda app, args: self._handle_sources(app, args),
            allow_when_locked=True,
            man_page=self._help_page("marketplace-sources.md"),
        )
        self._sdk.commands.register(
            "/marketplace:list",
            description="List extensions from marketplace catalog",
            handler=lambda app, args: self._handle_list(app, args),
            allow_when_locked=True,
            man_page=self._help_page("marketplace-list.md"),
        )
        self._sdk.commands.register(
            "/marketplace:pull",
            description="Pull marketplace catalog and optional install",
            handler=lambda app, args: self._handle_pull(app, args),
            allow_when_locked=True,
            man_page=self._help_page("marketplace-pull.md"),
        )
        self._sdk.commands.register(
            "/marketplace:install",
            description="Install one extension from marketplace catalog",
            handler=lambda app, args: self._handle_install(app, args),
            allow_when_locked=True,
            man_page=self._help_page("marketplace-install.md"),
        )
        self._sdk.commands.register(
            "/marketplace:uninstall",
            description="Uninstall one extension with keep or purge mode",
            handler=lambda app, args: self._handle_uninstall(app, args),
            allow_when_locked=True,
            man_page=self._help_page("marketplace-uninstall.md"),
        )
        self._commands_registered = True

    def _register_completion_provider(self) -> None:
        if self._completion_registered or self._sdk is None:
            return
        self._sdk.runtime.register_completion_provider(MarketplaceCompletionProvider(self._service))
        self._completion_registered = True

    def _handle_sources(self, _app: object, args: list[str]) -> str:
        try:
            parsed = parse_name_value_arguments(args, ())
            if parsed:
                raise ValueError("marketplace:sources takes no arguments. fix: run /marketplace:sources")
            rows = self._service.list_sources()
        except ValueError as error:
            return self._report_error(error)
        body = "\n".join(
            f"{row['name']}: {row['url']} (auth_provider={row['auth_provider'] or 'none'})" for row in rows
        )
        self._show_info("Marketplace sources", body or "No marketplace sources configured.")
        return f"listed {len(rows)} marketplace source(s)"

    def _handle_list(self, _app: object, args: list[str]) -> str:
        if not args:
            self._open_list_form(_app)
            return "opened marketplace list form"
        try:
            parsed = parse_name_value_arguments(args, ("source", "refresh"))
            refresh = self._service.resolve_bool(
                key="list.refresh",
                command_value=parsed.get("refresh"),
                cli_value=self._service.cli_default("list.refresh"),
            )
            rows = self._service.list_extensions(source=parsed.get("source"), refresh=refresh)
        except (ValueError, RuntimeError) as error:
            return self._report_error(error)
        body = "\n".join(f"{row['name']} {row['version']} - {row['description']}" for row in rows)
        self._show_info("Marketplace catalog", body or "No extension listed in catalog.")
        return f"listed {len(rows)} extension(s)"

    def _handle_pull(self, app: object, args: list[str]) -> str:
        if not args:
            self._open_pull_form(app)
            return "opened marketplace pull form"
        try:
            parsed = parse_name_value_arguments(
                args,
                ("source", "refresh", "install", "name"),
            )
            refresh = self._service.resolve_bool(
                key="pull.refresh",
                command_value=parsed.get("refresh"),
                cli_value=self._service.cli_default("pull.refresh"),
            )
            install = self._service.resolve_bool(
                key="pull.install",
                command_value=parsed.get("install"),
                cli_value=self._service.cli_default("pull.install"),
            )
            payload = self._service.pull_catalog(source=parsed.get("source"), force=refresh)
            installed_name = ""
            if install:
                installed_name = self._service.require_text(parsed.get("name"), "name")
                self._service.install_extension(installed_name, refresh=False, app=app)
        except (ValueError, RuntimeError) as error:
            return self._report_error(error)
        count = len(payload["extensions"])
        if installed_name == "":
            return f"pulled catalog with {count} extension(s)"
        return f"pulled catalog and installed {installed_name}"

    def _handle_install(self, app: object, args: list[str]) -> str:
        if not args:
            self._open_install_form(app)
            return "opened marketplace install form"
        try:
            parsed = parse_name_value_arguments(args, ("name", "refresh"))
            name = self._service.require_text(parsed.get("name"), "name")
            refresh = self._service.resolve_bool(
                key="install.refresh",
                command_value=parsed.get("refresh"),
                cli_value=self._service.cli_default("install.refresh"),
            )
            result = self._service.install_extension(name, refresh=refresh, app=app)
        except (ValueError, RuntimeError) as error:
            return self._report_error(error)
        if result["action"] == "reload-pending":
            return (
                f"installed {result['name']} from {result['install_source']}; "
                "reload starts when active work finishes"
            )
        return f"installed {result['name']} from {result['install_source']}"

    def _handle_uninstall(self, app: object, args: list[str]) -> str:
        if not args:
            self._open_uninstall_form(app)
            return "opened marketplace uninstall form"
        try:
            parsed = parse_name_value_arguments(args, ("name", "mode"))
            name = self._service.require_text(parsed.get("name"), "name")
            mode = self._service.parse_uninstall_mode(
                parsed.get("mode", self._service.cli_default("uninstall.mode")),
                "mode",
            )
            result = self._service.uninstall_extension(name, mode=mode, app=app)
        except (ValueError, RuntimeError) as error:
            return self._report_error(error)
        return f"uninstalled {result['name']} ({result['mode']})"

    def _capability_pull(self, payload: dict[str, object]) -> dict[str, object]:
        source = str(payload.get("source", "")).strip()
        refresh = self._service.resolve_bool(
            key="pull.refresh",
            command_value=payload.get("refresh"),
            cli_value=self._service.cli_default("pull.refresh"),
        )
        pulled = self._service.pull_catalog(source=source, force=refresh)
        return {
            "fetched_at": pulled["fetched_at"],
            "count": len(pulled["extensions"]),
            "extensions": pulled["extensions"],
        }

    def _capability_install(self, payload: dict[str, object]) -> dict[str, object]:
        name = self._service.require_text(payload.get("name"), "name")
        refresh = self._service.resolve_bool(
            key="install.refresh",
            command_value=payload.get("refresh"),
            cli_value=self._service.cli_default("install.refresh"),
        )
        return self._service.install_extension(name, refresh=refresh, app=None)

    def _capability_uninstall(self, payload: dict[str, object]) -> dict[str, object]:
        name = self._service.require_text(payload.get("name"), "name")
        mode = self._service.parse_uninstall_mode(
            payload.get("mode", self._service.cli_default("uninstall.mode")),
            "mode",
        )
        return self._service.uninstall_extension(name, mode=mode, app=None)

    def _open_list_form(self, app: object) -> None:
        if self._sdk is None:
            return
        source_names = [row["name"] for row in self._service.list_sources()]
        schema = {
            "title": "Marketplace list",
            "message": "List extension catalog entries.",
            "fields": [
                {
                    "name": "source",
                    "label": "Source",
                    "kind": "dropdown",
                    "value": source_names[0] if source_names else "",
                    "required": False,
                    "options": source_names,
                },
                {
                    "name": "refresh",
                    "label": "Refresh",
                    "kind": "checkbox",
                    "value": self._service.resolve_bool(
                        key="list.refresh",
                        command_value=None,
                        cli_value=self._service.cli_default("list.refresh"),
                    ),
                    "required": False,
                },
            ],
            "submit_label": "List",
            "cancel_label": "Cancel",
        }
        self._sdk.runtime.open_input_form_popup(
            schema=schema,
            on_done=lambda values: self._on_list_form_done(app, values),
        )

    def _on_list_form_done(self, app: object, values: dict[str, object] | None) -> None:
        if values is None:
            return
        source = str(values.get("source", "")).strip()
        refresh = False
        try:
            refresh = self._service.resolve_bool(
                key="list.refresh",
                command_value=values.get("refresh"),
                cli_value=self._service.cli_default("list.refresh"),
            )
            rows = self._service.list_extensions(source=source or None, refresh=refresh)
        except (ValueError, RuntimeError) as error:
            self._report_error(error)
            return
        if not rows:
            self._show_info("Marketplace catalog", "No extension listed in catalog.")
            return
        self._open_catalog_table(app, rows)

    def _open_catalog_table(self, app: object, rows: list[dict[str, object]]) -> None:
        if self._sdk is None:
            return
        screen = MarketplaceCatalogScreen(
            runtime=self._sdk.runtime,
            service=self._service,
            app=app,
            state_dir=self._service.state_directory(),
        )
        screen.open(rows)

    def _open_pull_form(self, app: object) -> None:
        if self._sdk is None:
            return
        source_names = [row["name"] for row in self._service.list_sources()]
        schema = {
            "title": "Marketplace pull",
            "message": "Pull one source or all sources.",
            "fields": [
                {
                    "name": "source",
                    "label": "Source",
                    "kind": "dropdown",
                    "value": source_names[0] if source_names else "",
                    "required": False,
                    "options": source_names,
                },
                {
                    "name": "refresh",
                    "label": "Refresh",
                    "kind": "checkbox",
                    "value": self._service.resolve_bool(
                        key="pull.refresh",
                        command_value=None,
                        cli_value=self._service.cli_default("pull.refresh"),
                    ),
                    "required": False,
                },
                {
                    "name": "install",
                    "label": "Install after pull",
                    "kind": "checkbox",
                    "value": self._service.resolve_bool(
                        key="pull.install",
                        command_value=None,
                        cli_value=self._service.cli_default("pull.install"),
                    ),
                    "required": False,
                },
                {
                    "name": "name",
                    "label": "Extension name",
                    "kind": "text",
                    "value": "",
                    "required": False,
                },
            ],
            "submit_label": "Run",
            "cancel_label": "Cancel",
        }
        self._sdk.runtime.open_input_form_popup(
            schema=schema,
            on_done=lambda values: self._on_pull_form_done(app, values),
        )

    def _open_install_form(self, app: object) -> None:
        if self._sdk is None:
            return
        names = list(self._service.cached_extension_names())
        schema = {
            "title": "Marketplace install",
            "message": "Install one extension from the catalog.",
            "fields": [
                {
                    "name": "name",
                    "label": "Extension",
                    "kind": "dropdown",
                    "value": names[0] if names else "",
                    "required": True,
                    "options": names,
                },
                {
                    "name": "refresh",
                    "label": "Refresh catalog",
                    "kind": "checkbox",
                    "value": self._service.resolve_bool(
                        key="install.refresh",
                        command_value=None,
                        cli_value=self._service.cli_default("install.refresh"),
                    ),
                    "required": False,
                },
            ],
            "submit_label": "Install",
            "cancel_label": "Cancel",
        }
        self._sdk.runtime.open_input_form_popup(
            schema=schema,
            on_done=lambda values: self._on_install_form_done(app, values),
        )

    def _open_uninstall_form(self, app: object) -> None:
        if self._sdk is None:
            return
        names = list(self._service.cached_extension_names())
        schema = {
            "title": "Marketplace uninstall",
            "message": "Uninstall one extension.",
            "fields": [
                {
                    "name": "name",
                    "label": "Extension",
                    "kind": "dropdown",
                    "value": names[0] if names else "",
                    "required": True,
                    "options": names,
                },
                {
                    "name": "mode",
                    "label": "Mode",
                    "kind": "dropdown",
                    "value": self._service.cli_default("uninstall.mode"),
                    "required": True,
                    "options": list(self._service.uninstall_modes()),
                },
            ],
            "submit_label": "Uninstall",
            "cancel_label": "Cancel",
        }
        self._sdk.runtime.open_input_form_popup(
            schema=schema,
            on_done=lambda values: self._on_uninstall_form_done(app, values),
        )

    def _on_pull_form_done(self, app: object, values: dict[str, object] | None) -> None:
        if values is None:
            return
        source = str(values.get("source", "")).strip()
        refresh = self._service.resolve_bool(
            key="pull.refresh",
            command_value=values.get("refresh"),
            cli_value=self._service.cli_default("pull.refresh"),
        )
        install = self._service.resolve_bool(
            key="pull.install",
            command_value=values.get("install"),
            cli_value=self._service.cli_default("pull.install"),
        )
        name = str(values.get("name", "")).strip()
        try:
            self._service.pull_catalog(source=source, force=refresh)
            if install:
                if not name:
                    raise ValueError("install=true requires name=<extension>. fix: set the extension name")
                self._service.install_extension(name, refresh=False, app=app)
        except (ValueError, RuntimeError) as error:
            self._report_error(error)
            return
        self._show_info("Marketplace pull", "Pull completed.")

    def _on_install_form_done(self, app: object, values: dict[str, object] | None) -> None:
        if values is None:
            return
        name = str(values.get("name", "")).strip()
        refresh = self._service.resolve_bool(
            key="install.refresh",
            command_value=values.get("refresh"),
            cli_value=self._service.cli_default("install.refresh"),
        )
        if not name:
            self._report_error(ValueError("missing input 'name'. fix: set name=<extension>"))
            return
        try:
            result = self._service.install_extension(name, refresh=refresh, app=app)
        except (ValueError, RuntimeError) as error:
            self._report_error(error)
            return
        self._show_info(
            "Marketplace install",
            f"Installed {result['name']} from {result['install_source']}.",
        )

    def _on_uninstall_form_done(self, app: object, values: dict[str, object] | None) -> None:
        if values is None:
            return
        name = str(values.get("name", "")).strip()
        mode = self._service.parse_uninstall_mode(
            values.get("mode", self._service.cli_default("uninstall.mode")),
            "mode",
        )
        if not name:
            self._report_error(ValueError("missing input 'name'. fix: set name=<extension>"))
            return
        try:
            result = self._service.uninstall_extension(name, mode=mode, app=app)
        except (ValueError, RuntimeError) as error:
            self._report_error(error)
            return
        self._show_info("Marketplace uninstall", f"Uninstalled {result['name']} ({result['mode']}).")

    def _show_info(self, title: str, text: str) -> None:
        if self._sdk is None:
            return
        self._sdk.runtime.show_bottom_panel(title, text)

    def _report_error(self, error: Exception) -> str:
        message = str(error)
        if self._sdk is not None:
            self._sdk.runtime.show_bottom_panel("Marketplace error", message)
        return message

    @staticmethod
    def _resolve_tui_sdk(services: object | None) -> object | None:
        if services is None:
            return None
        contains = getattr(services, "__contains__", None)
        get_value = getattr(services, "get", None)
        if not callable(contains) or not callable(get_value):
            return None
        if not contains("tui.sdk"):
            return None
        return get_value("tui.sdk")

    def _help_page(self, file_name: str) -> str:
        if self._root is None:
            raise ValueError(
                f"brave-marketplace has no extension root for help page '{file_name}'. "
                "fix: load the extension through the engine or the TUI install path"
            )
        return (self._root / "resources" / "help" / file_name).read_text(encoding="utf-8")
