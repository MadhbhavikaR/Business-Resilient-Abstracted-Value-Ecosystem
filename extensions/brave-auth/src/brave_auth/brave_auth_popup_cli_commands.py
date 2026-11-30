"""Headless CLI commands for the auth popups."""

from __future__ import annotations

from brave_core_sdk import CliCommand

from brave_auth_authorization_header_popup.brave_auth_authorization_header_popup_cli import (
    AuthAuthorizationHeaderPopupCli,
)
from brave_auth_basic_popup.brave_auth_basic_popup_cli import AuthBasicPopupCli
from brave_auth_capture_popup.brave_auth_capture_popup_cli import AuthCapturePopupCli
from brave_auth_client_credentials_popup.brave_auth_client_credentials_popup_cli import (
    AuthClientCredentialsPopupCli,
)
from brave_auth_device_popup.brave_auth_device_popup_cli import AuthDevicePopupCli
from brave_auth_environment_popup.brave_auth_environment_popup_cli import AuthEnvironmentPopupCli
from brave_auth.brave_auth_mode_popup.brave_auth_mode_popup_cli import AuthModePopupCli
from brave_auth_personal_access_token_popup.brave_auth_personal_access_token_popup_cli import (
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
            AuthCapturePopupCli(),
        )
        return (
            AuthModePopupCli().command(),
            *(cli.command() for cli in kind_clis),
        )
