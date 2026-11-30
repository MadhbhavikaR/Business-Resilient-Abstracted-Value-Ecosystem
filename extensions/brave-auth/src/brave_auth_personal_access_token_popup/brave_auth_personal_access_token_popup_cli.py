"""Headless CLI for the personal access token auth popup."""

from __future__ import annotations

from typing import ClassVar

from brave_core_sdk import CliParameter

from brave_auth_personal_access_token_popup.brave_auth_personal_access_token_popup_controller import (
    AuthPersonalAccessTokenPopupController,
)
from brave_auth.brave_auth_popup_cli_base import AuthPopupCli


class AuthPersonalAccessTokenPopupCli(AuthPopupCli):
    """Validate personal access token popup input from the command line."""

    CONTROLLER: ClassVar[type] = AuthPersonalAccessTokenPopupController
    SUMMARY: ClassVar[str] = "Validate personal access token popup input (token)."
    PARAMETERS: ClassVar[tuple[CliParameter, ...]] = (
        CliParameter(name="token", description="Personal access token.", required=True),
    )
    SECRET_KEYS: ClassVar[frozenset[str]] = frozenset({"token"})
