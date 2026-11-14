"""BRAVE extension entry point exposing the shared HTTP client service."""

from __future__ import annotations

from brave_core_sdk import CliCommand, CliExtensionContract, CliInvocation, ExtensionContract

from http_client.http_client_http_cli_commands import HttpCliCommands
from http_client.http_client_http_client import HttpClient
from http_client.services.http_client_service import HttpClientService


class HttpClientExtension(ExtensionContract):
    """Service provider: exposes a configured ``HttpClient`` as "http.client"."""

    def __init__(self) -> None:
        super().__init__(
            name="http-client",
            version="0.1.0",
            capabilities=("http.request", "http.request.advanced"),
        )
        self.client = HttpClient()

    def on_initialize(self, config=None) -> None:
        section = dict(config or {})
        self.client = HttpClientService.from_config(section)

    def provide_services(self, context) -> dict[str, object]:
        return {"http.client": self.client}

    def cli_contract(self) -> CliExtensionContract:
        return CliExtensionContract(
            extension_name=self.name,
            strategy="cli-first",
            invocations=(
                CliInvocation(
                    command="brave exec --extension extensions/http-client http:get /",
                    summary="Expose shared http.client service in CLI-first runs.",
                ),
            ),
        )

    def cli_commands(self) -> tuple[CliCommand, ...]:
        return HttpCliCommands(self.client).commands()

    def run(self, context):
        """Service providers have nothing to publish."""
        return []
