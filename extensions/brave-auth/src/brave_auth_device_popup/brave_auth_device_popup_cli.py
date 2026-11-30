"""Headless CLI for the device-code auth popup."""

from __future__ import annotations

from typing import ClassVar

from brave_core_sdk import CliParameter

from brave_auth_device_popup.brave_auth_device_popup_controller import AuthDevicePopupController
from brave_auth.brave_auth_popup_cli_base import AuthPopupCli


class AuthDevicePopupCli(AuthPopupCli):
    """Validate device-code popup input from the command line."""

    CONTROLLER: ClassVar[type] = AuthDevicePopupController
    SUMMARY: ClassVar[str] = "Validate device-code popup input (code and verification URL)."
    PARAMETERS: ClassVar[tuple[CliParameter, ...]] = (
        CliParameter(
            name="user_code",
            description="Device code shown to the user.",
            required=True,
        ),
        CliParameter(
            name="verification_url",
            description="URL where the user enters the device code.",
            required=True,
        ),
        CliParameter(
            name="message",
            description="Optional instructions shown with the code.",
        ),
    )
