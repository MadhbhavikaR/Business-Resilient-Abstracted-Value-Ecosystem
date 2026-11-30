"""Headless CLI for the client credentials auth popup."""

from __future__ import annotations

from typing import ClassVar

from brave_core_sdk import CliParameter

from brave_auth_client_credentials_popup.brave_auth_client_credentials_popup_controller import (
    AuthClientCredentialsPopupController,
)
from brave_auth.brave_auth_popup_cli_base import AuthPopupCli


class AuthClientCredentialsPopupCli(AuthPopupCli):
    """Confirm the client credentials popup. It takes no input."""

    CONTROLLER: ClassVar[type] = AuthClientCredentialsPopupController
    SUMMARY: ClassVar[str] = "Confirm the client credentials auth popup (no input)."
    PARAMETERS: ClassVar[tuple[CliParameter, ...]] = ()
    SECRET_KEYS: ClassVar[frozenset[str]] = frozenset()
