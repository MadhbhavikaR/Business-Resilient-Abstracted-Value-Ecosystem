"""BRAVE extension entry point exposing the shared HTTP client service."""

from __future__ import annotations

from brave_core_sdk import CliExtensionContract, CliInvocation, ExtensionContract

from http_client import HttpClient
from services.http_client_service import HttpClientService


class HttpClientExtension(ExtensionContract):
    """Service provider: exposes a configured ``HttpClient`` as "http.client"."""

    def __init__(self) -> None:
        super().__init__(
            name="http-client",
            version="1.0",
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
                    command="./bin/brave-cli.sh extensions/http-client",
                    summary="Expose shared http.client service in CLI-first runs.",
                ),
            ),
        )

    def run(self, context):
        """Service providers have nothing to publish."""
        return []
