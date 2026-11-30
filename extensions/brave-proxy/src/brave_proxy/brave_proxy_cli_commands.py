"""Headless CLI commands for the brave-proxy extension."""

from __future__ import annotations

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_proxy.brave_proxy_service import BraveProxyService
from brave_proxy.brave_proxy_settings import BraveProxySettings


class BraveProxyCliCommands:
    """Build the proxy CLI commands. The service does the work; handlers shape output."""

    def __init__(self, service: BraveProxyService) -> None:
        self._service = service

    def commands(self) -> tuple[CliCommand, ...]:
        purpose_param = CliParameter(
            name="purpose",
            description="Caller that uses the proxy: external or mcp",
            choices=BraveProxySettings.PURPOSES,
        )
        return (
            CliCommand(
                name="proxy:preflight",
                summary="Check that an auth provider can reach its target through the proxy policy",
                parameters=(
                    CliParameter(
                        name="extension",
                        description="Extension that makes the call. Must be listed in brave-proxy",
                        required=True,
                    ),
                    CliParameter(
                        name="provider",
                        description="Auth provider name from extensions.auth.providers",
                        required=True,
                        positional=True,
                    ),
                    CliParameter(
                        name="probe_target",
                        description="Path or URL to probe. Default is /",
                    ),
                    purpose_param,
                ),
                handler=self._preflight,
            ),
            CliCommand(
                name="proxy:env",
                summary="Print the proxy environment variables for an extension",
                parameters=(
                    CliParameter(
                        name="extension",
                        description="Extension that asks for the proxy. Must be listed in brave-proxy",
                        required=True,
                    ),
                    CliParameter(
                        name="proxy_url",
                        description="Proxy URL. Default is extensions.brave-proxy.proxy_url",
                    ),
                    CliParameter(
                        name="no_proxy",
                        description="Hosts that skip the proxy. Default is extensions.brave-proxy.no_proxy",
                    ),
                    purpose_param,
                ),
                handler=self._env,
            ),
        )

    def _preflight(self, args: dict[str, str]) -> CliResult:
        result = self._service.preflight(dict(args))
        if not result["ok"]:
            raise RuntimeError(
                f"brave-proxy preflight failed for '{result['provider']}': {result['summary']}. "
                f"{result['fix']}"
            )
        return CliResult(text=str(result["summary"]), data=result)

    def _env(self, args: dict[str, str]) -> CliResult:
        result = self._service.env(dict(args))
        if not result["proxied"]:
            text = f"extension '{result['extension']}' is blacklisted. No proxy is applied."
        else:
            text = "\n".join(f"{key}={value}" for key, value in result["env"].items())
        return CliResult(text=text, data=result)
