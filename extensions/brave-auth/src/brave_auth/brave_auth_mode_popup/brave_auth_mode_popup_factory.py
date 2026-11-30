"""Factory for the auth mode popups."""

from __future__ import annotations

from collections.abc import Mapping
from typing import ClassVar

from brave_core_sdk import CliParameter

from brave_auth_client_credentials_popup.brave_auth_client_credentials_popup_cli import (
    AuthClientCredentialsPopupCli,
)
from brave_auth_environment_popup.brave_auth_environment_popup_cli import AuthEnvironmentPopupCli
from brave_auth.brave_auth_popup_cli_base import AuthPopupCli
from brave_auth_basic_popup.brave_auth_basic_popup_cli import AuthBasicPopupCli
from brave_auth_authorization_header_popup.brave_auth_authorization_header_popup_cli import (
    AuthAuthorizationHeaderPopupCli,
)
from brave_auth_personal_access_token_popup.brave_auth_personal_access_token_popup_cli import (
    AuthPersonalAccessTokenPopupCli,
)


class AuthModePopupFactory:
    """Build the auth mode popup for each auth kind and expose the kind CLIs."""

    _CLIS: ClassVar[Mapping[str, AuthPopupCli]] = {
        cli.kind: cli
        for cli in (
            AuthBasicPopupCli(),
            AuthPersonalAccessTokenPopupCli(),
            AuthAuthorizationHeaderPopupCli(),
            AuthEnvironmentPopupCli(),
            AuthClientCredentialsPopupCli(),
        )
    }

    @classmethod
    def kinds(cls) -> tuple[str, ...]:
        """Return the supported auth kind names."""
        return tuple(cls._CLIS)

    @classmethod
    def kind_clis(cls) -> tuple[AuthPopupCli, ...]:
        """Return one headless CLI for each auth kind."""
        return tuple(cls._CLIS.values())

    @classmethod
    def cli_for(cls, kind: str) -> AuthPopupCli:
        """Return the headless CLI for one auth kind.

        Raises:
            ValueError: The kind is not supported.
        """
        cli = cls._CLIS.get(kind)
        if cli is None:
            raise ValueError(f"unknown auth popup kind '{kind}'. fix: use one of {', '.join(cls.kinds())}")
        return cli

    @classmethod
    def merged_parameters(cls) -> tuple[CliParameter, ...]:
        """Return every kind parameter once, all optional, for the mode CLI."""
        merged: dict[str, CliParameter] = {}
        for cli in cls._CLIS.values():
            for param in cli.PARAMETERS:
                merged.setdefault(
                    param.name,
                    CliParameter(name=param.name, description=param.description),
                )
        return tuple(merged.values())
