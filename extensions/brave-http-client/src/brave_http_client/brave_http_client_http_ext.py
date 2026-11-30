"""BRAVE extension entry point exposing the shared HTTP client service."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from brave_core_sdk import CliCommand, CliExtensionContract, CliInvocation, ExtensionContract

from brave_http_client.brave_http_client_http_cli_commands import HttpCliCommands
from brave_http_client.brave_http_client_http_client import HttpClient
from brave_http_client.brave_http_client_runtime_binding import HttpRuntimeBinding
from brave_http_client.services.brave_http_client_service import HttpClientService


class HttpClientExtension(ExtensionContract):
    """Service provider: exposes a configured ``HttpClient`` as "http.client"."""

    def __init__(self) -> None:
        super().__init__(
            name="brave-http-client",
            version="0.1.0",
            capabilities=("http.request", "http.request.advanced"),
        )
        self._runtime = HttpRuntimeBinding()
        self.client = HttpClient(runtime=self._runtime)

    def on_initialize(self, config=None) -> None:
        section = dict(config or {})
        self.client = HttpClientService.from_config(section, self._runtime)

    def provide_services(self, context) -> dict[str, object]:
        self._runtime.bind(context.config, context.services)
        return {"http.client": self.client}

    def cli_contract(self) -> CliExtensionContract:
        return CliExtensionContract(
            extension_name=self.name,
            strategy="cli-first",
            invocations=(
                CliInvocation(
                    command="brave exec --extension extensions/brave-http-client http:get /",
                    summary="Expose shared http.client service in CLI-first runs.",
                ),
            ),
        )

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        return HttpCliCommands(self.client).commands()

    def run(self, context):
        """Service providers have nothing to publish."""
        return []
