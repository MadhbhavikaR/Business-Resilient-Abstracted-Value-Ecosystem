"""BRAVE extension entry point exposing the Auth provider service."""

from __future__ import annotations

import logging
from collections.abc import Mapping

from brave_core_sdk import CliExtensionContract, CliInvocation, ExtensionContract, Output

from auth_client import OAuthClient
from services.auth_provider_service import AuthProviderService


_log: logging.Logger = logging.getLogger(__name__)


class AuthExtension(ExtensionContract):
    """Service provider: exposes an ``AuthClient`` as the "auth" service."""

    def __init__(self) -> None:
        super().__init__(name="auth", version="1.0", capabilities=("auth",))
        self.client = OAuthClient(None, None, {})  # replaced in provide_services()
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
        self.client = AuthProviderService.build_client(services, self._section)
        store = services.get("secrets.store") if isinstance(services, Mapping) else None
        self._store = store
        _log.info(
            "auth providers loaded: %s",
            ", ".join(self.client.provider_names()) or "(none)",
        )
        return {"auth": self.client}

    def cli_contract(self) -> CliExtensionContract:
        return CliExtensionContract(
            extension_name=self.name,
            strategy="cli-first",
            invocations=(
                CliInvocation(
                    command="./bin/brave-cli.sh extensions/auth",
                    summary="Expose auth service and token acquisition in CLI-first runs.",
                ),
            ),
        )

    def run(self, context: object) -> list[Output]:
        """Service providers have nothing to publish."""
        return []
