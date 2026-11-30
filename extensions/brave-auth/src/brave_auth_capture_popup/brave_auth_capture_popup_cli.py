"""Headless CLI for the bearer-token capture consent popup."""

from __future__ import annotations

from typing import ClassVar

from brave_core_sdk import CliParameter

from brave_auth.brave_auth_popup_cli_base import AuthPopupCli
from brave_auth_capture_popup.brave_auth_capture_popup_controller import AuthCapturePopupController


class AuthCapturePopupCli(AuthPopupCli):
    """Validate capture consent input from the command line."""

    CONTROLLER: ClassVar[type] = AuthCapturePopupController
    SUMMARY: ClassVar[str] = "Validate bearer-token capture consent input (provider and origin)."
    PARAMETERS: ClassVar[tuple[CliParameter, ...]] = (
        CliParameter(
            name="provider",
            description="Auth provider name that receives the captured token.",
            required=True,
        ),
        CliParameter(
            name="origin",
            description="Site origin the token is captured from, for example https://host.",
            required=True,
        ),
    )
