"""Headless CLI for the environment auth popup."""

from __future__ import annotations

from typing import ClassVar

from brave_core_sdk import CliParameter

from brave_auth_environment_popup.brave_auth_environment_popup_controller import (
    AuthEnvironmentPopupController,
)
from brave_auth.brave_auth_popup_cli_base import AuthPopupCli


class AuthEnvironmentPopupCli(AuthPopupCli):
    """Confirm the environment popup. It takes no input."""

    CONTROLLER: ClassVar[type] = AuthEnvironmentPopupController
    SUMMARY: ClassVar[str] = "Confirm the environment auth popup (no input)."
    PARAMETERS: ClassVar[tuple[CliParameter, ...]] = ()
    SECRET_KEYS: ClassVar[frozenset[str]] = frozenset()
