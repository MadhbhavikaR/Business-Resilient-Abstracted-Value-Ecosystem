"""Entry point for the brave-proxy extension."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from brave_core_sdk import CliCommand, ExtensionContract, ExtensionNameRegistry

from brave_proxy.brave_proxy_cli_commands import BraveProxyCliCommands
from brave_proxy.brave_proxy_lists import BraveProxyLists
from brave_proxy.brave_proxy_service import BraveProxyService
from brave_proxy.brave_proxy_settings import BraveProxySettings
from brave_proxy.brave_proxy_settings_screen import BraveProxySettingsScreen
from brave_proxy.brave_proxy_tui import BraveProxyTui

_AUTH_SERVICE = "auth"
_ENGINE_REGISTRY_SERVICE = "engine.registry"
_TUI_SDK_SERVICE = "tui.sdk"
_STATE_DIR_NAME = "brave-proxy"


def _state_dir() -> Path:
    return Path(str(os.environ.get("BRAVE_HOME", "~/.brave"))).expanduser() / _STATE_DIR_NAME


class BraveProxyExtension(ExtensionContract):
    """Provide the ``proxy.preflight`` and ``proxy.env`` capabilities."""

    def __init__(self) -> None:
        super().__init__(
            name="brave-proxy",
            version="0.1.0",
            capabilities=("proxy.preflight", "proxy.env"),
        )
        self._settings = BraveProxySettings()
        # Replaced in provide_services() once the auth service is bound.
        self._service = BraveProxyService(
            self._settings, None, BraveProxyLists(_state_dir() / "extension-lists.json")
        )

    def on_initialize(self, config: object | None = None) -> None:
        """Read the flat ``extensions.brave-proxy.*`` settings."""
        flat: dict[str, object] = {}
        if isinstance(config, Mapping):
            flat = {str(key): value for key, value in config.items()}
        self._settings = BraveProxySettings.from_config(flat)
        self._service = BraveProxyService(
            self._settings, None, BraveProxyLists(_state_dir() / "extension-lists.json")
        )

    def provide_services(self, context: object) -> dict[str, object]:
        """Bind the auth service, reconcile the lists, and register TUI commands when the TUI is present."""
        services: Any = getattr(context, "services", None) or {}
        auth_service = services.get(_AUTH_SERVICE) if _AUTH_SERVICE in services else None
        state_dir = _state_dir()
        lists = BraveProxyLists(state_dir / "extension-lists.json")
        lists.reconcile(self._installed_names(services, state_dir))
        self._service = BraveProxyService(self._settings, auth_service, lists)
        if _TUI_SDK_SERVICE in services:
            sdk = services.get(_TUI_SDK_SERVICE)
            screen = BraveProxySettingsScreen(sdk.runtime, lists, state_dir)
            BraveProxyTui(sdk, self._service, screen).register()
        return {
            "proxy.preflight": self._service.preflight,
            "proxy.env": self._service.env,
        }

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        return BraveProxyCliCommands(self._service).commands()

    def run(self, context: object) -> list[Any]:
        """Service providers have nothing to publish."""
        return []

    @staticmethod
    def _installed_names(services: Any, state_dir: Path) -> tuple[str, ...]:
        """Union of the persisted install names and the names the engine loaded."""
        names = set(ExtensionNameRegistry(state_dir.parent / "extension-names.json").names())
        if _ENGINE_REGISTRY_SERVICE in services:
            names.update(services.get(_ENGINE_REGISTRY_SERVICE).names)
        return tuple(sorted(names))
