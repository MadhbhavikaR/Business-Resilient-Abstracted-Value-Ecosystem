"""BRAVE extension entry point exposing the Auth provider service."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from brave_core_sdk import (
    CliCommand,
    CliExtensionContract,
    CliInvocation,
    ExtensionContract,
    Output,
)

from brave_auth.brave_auth_cli_commands import AuthCliCommands
from brave_auth.brave_auth_popup_cli_commands import AuthPopupCliCommands
from brave_auth.brave_auth_client import OAuthClient
from brave_auth.brave_auth_secret_lock_gate import AuthSecretLockGate
from brave_auth.brave_auth_ui_port import AuthUiPort
from brave_core_sdk.blocking_gate import BLOCKING_GATE_SERVICE
from brave_auth_services.brave_auth_provider_service import AuthProviderService


_log: logging.Logger = logging.getLogger(__name__)
_TUI_SDK_SERVICE = "tui.sdk"


class AuthExtension(ExtensionContract):
    """Service provider: exposes an ``AuthClient`` as the "auth" service."""

    def __init__(self) -> None:
        super().__init__(name="brave-auth", version="0.1.0", capabilities=("auth",))
        # replaced in provide_services()
        self.client = OAuthClient(None, None, {}, ui=AuthUiPort(lambda: None))
        self.lock_gate = AuthSecretLockGate(None, None)  # replaced in provide_services()
        self._store = None
        self._section: dict[str, object] = {}

    def on_initialize(self, config: object | None = None) -> None:
        """Convert the flat dotted section into nested provider settings."""
        flat: dict[str, object] = {}
        if isinstance(config, Mapping):
            flat = {str(key): value for key, value in config.items()}
        self._section = AuthProviderService.inflate_dotted(flat) if flat else {}

    def provide_services(self, context: object) -> dict[str, object]:
        """Register the shared OAuth client under service name "auth"."""
        services: object = getattr(context, "services", {})  # standalone contexts may lack it
        ui = AuthUiPort(lambda: self._resolve_tui_sdk(services))
        self.client = AuthProviderService.build_client(services, self._section, ui)
        store = services.get("secrets.store")  # type: ignore[attr-defined]
        self._store = store
        gate = services.get(BLOCKING_GATE_SERVICE) if BLOCKING_GATE_SERVICE in services else None  # type: ignore[operator]
        self.lock_gate = AuthSecretLockGate(gate, store)
        self.lock_gate.block_if_locked()
        _log.info(
            "auth providers loaded: %s",
            ", ".join(self.client.provider_names()) or "(none)",
        )
        return {"auth": self.client}

    @staticmethod
    def _resolve_tui_sdk(services: object) -> object | None:
        """Return the TUI SDK when a TUI extension registered it; otherwise None."""
        if _TUI_SDK_SERVICE not in services:  # type: ignore[operator]
            return None
        return services.get(_TUI_SDK_SERVICE)  # type: ignore[attr-defined]

    def cli_contract(self) -> CliExtensionContract:
        return CliExtensionContract(
            extension_name=self.name,
            strategy="cli-first",
            invocations=(
                CliInvocation(
                    command="brave exec --extension extensions/brave-auth auth:providers",
                    summary="Expose auth service and token acquisition in CLI-first runs.",
                ),
            ),
        )

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        return AuthCliCommands(self.client).commands() + AuthPopupCliCommands().commands()

    def run(self, context: object) -> list[Output]:
        """Service providers have nothing to publish."""
        return []
