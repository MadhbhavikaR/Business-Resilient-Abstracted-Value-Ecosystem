"""Headless CLI commands for the auth popups."""

from __future__ import annotations

from brave_core_sdk import CliCommand

from auth_authorization_header_popup.auth_authorization_header_popup_cli import (
    AuthAuthorizationHeaderPopupCli,
)
from auth_basic_popup.auth_basic_popup_cli import AuthBasicPopupCli
from auth_client_credentials_popup.auth_client_credentials_popup_cli import (
    AuthClientCredentialsPopupCli,
)
from auth_device_popup.auth_device_popup_cli import AuthDevicePopupCli
from auth_environment_popup.auth_environment_popup_cli import AuthEnvironmentPopupCli
from auth.auth_mode_popup.auth_mode_popup_cli import AuthModePopupCli
from auth_personal_access_token_popup.auth_personal_access_token_popup_cli import (
    AuthPersonalAccessTokenPopupCli,
)


class AuthPopupCliCommands:
    """Build every auth popup CLI command."""

    def commands(self) -> tuple[CliCommand, ...]:
        """Return the mode command, one command per kind, and the device command."""
        kind_clis = (
            AuthBasicPopupCli(),
            AuthPersonalAccessTokenPopupCli(),
            AuthAuthorizationHeaderPopupCli(),
            AuthEnvironmentPopupCli(),
            AuthClientCredentialsPopupCli(),
            AuthDevicePopupCli(),
        )
        return (
            AuthModePopupCli().command(),
            *(cli.command() for cli in kind_clis),
        )
