"""Headless CLI commands for the auth extension."""

from __future__ import annotations

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_auth.brave_auth_client import OAuthClient


class AuthCliCommands:
    """Build the auth CLI commands. The auth client does the work; handlers shape output."""

    def __init__(self, client: OAuthClient) -> None:
        self._client = client

    def commands(self) -> tuple[CliCommand, ...]:
        return (
            CliCommand(
                name="auth:providers",
                summary="List the configured auth providers",
                handler=self._list_providers,
            ),
            CliCommand(
                name="auth:check",
                summary="Acquire a token for a provider and report success (token is not printed)",
                parameters=(
                    CliParameter(
                        name="provider",
                        description="Provider name from extensions.brave-auth.providers",
                        required=True,
                        positional=True,
                    ),
                    CliParameter(
                        name="env",
                        description="Optional environment name for the provider settings",
                    ),
                ),
                handler=self._check_provider,
            ),
        )

    def _list_providers(self, _args: dict[str, str]) -> CliResult:
        providers = list(self._client.provider_names())
        if not providers:
            return CliResult(
                text="no auth providers configured. "
                "fix: add providers under extensions.brave-auth.providers in config",
                data={"providers": []},
            )
        return CliResult(text="\n".join(providers), data={"providers": providers})

    def _check_provider(self, args: dict[str, str]) -> CliResult:
        provider = args["provider"]
        env = args.get("env") or None
        token = self._client.get_access_token(provider, env=env)
        text = f"provider '{provider}': token acquired ({len(token)} characters, not printed)"
        return CliResult(
            text=text,
            data={"provider": provider, "token_acquired": True, "token_length": len(token)},
        )
