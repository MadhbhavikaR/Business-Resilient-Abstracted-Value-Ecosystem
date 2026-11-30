"""Headless CLI for the basic auth popup."""

from __future__ import annotations

from typing import ClassVar

from brave_core_sdk import CliParameter

from brave_auth_basic_popup.brave_auth_basic_popup_controller import AuthBasicPopupController
from brave_auth.brave_auth_popup_cli_base import AuthPopupCli


class AuthBasicPopupCli(AuthPopupCli):
    """Validate basic auth popup input from the command line."""

    CONTROLLER: ClassVar[type] = AuthBasicPopupController
    SUMMARY: ClassVar[str] = "Validate basic auth popup input (username and password)."
    PARAMETERS: ClassVar[tuple[CliParameter, ...]] = (
        CliParameter(name="username", description="Basic auth username.", required=True),
        CliParameter(name="password", description="Basic auth password.", required=True),
    )
    SECRET_KEYS: ClassVar[frozenset[str]] = frozenset({"password"})
