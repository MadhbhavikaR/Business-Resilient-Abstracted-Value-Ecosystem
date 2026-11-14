"""Headless CLI for the authorization header auth popup."""

from __future__ import annotations

from typing import ClassVar

from brave_core_sdk import CliParameter

from auth_authorization_header_popup.auth_authorization_header_popup_controller import (
    AuthAuthorizationHeaderPopupController,
)
from auth.auth_popup_cli_base import AuthPopupCli


class AuthAuthorizationHeaderPopupCli(AuthPopupCli):
    """Validate authorization header popup input from the command line."""

    CONTROLLER: ClassVar[type] = AuthAuthorizationHeaderPopupController
    SUMMARY: ClassVar[str] = "Validate authorization header popup input (authorization_header)."
    PARAMETERS: ClassVar[tuple[CliParameter, ...]] = (
        CliParameter(
            name="authorization_header",
            description="Full Authorization header value.",
            required=True,
        ),
    )
    SECRET_KEYS: ClassVar[frozenset[str]] = frozenset({"authorization_header"})
