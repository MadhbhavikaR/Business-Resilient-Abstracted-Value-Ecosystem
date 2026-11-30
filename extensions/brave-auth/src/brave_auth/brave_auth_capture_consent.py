"""Ask the user before any bearer-token capture starts."""

from __future__ import annotations

from brave_core_sdk.interaction.interaction_service import InteractionService
from brave_core_sdk.interaction.stdin_interaction_renderer import StdinInteractionRenderer
from brave_tui_sdk.extension_sdk import TuiExtensionSdk

from brave_auth_capture_popup.brave_auth_capture_popup_controller import AuthCapturePopupController
from brave_auth_capture_popup.brave_auth_capture_popup_model import AuthCapturePopupModel


class AuthCaptureConsent:
    """Return True only when the user explicitly allows the capture."""

    def __init__(self, sdk: TuiExtensionSdk | None) -> None:
        self._sdk = sdk

    def confirm(self, provider: str, origin: str) -> bool:
        """Show the capture notice and wait for the user's answer.

        With a TUI, the capture popup asks. Otherwise the interaction service asks
        on the terminal. A cancelled or empty answer declines.
        """
        model = AuthCapturePopupModel(provider=provider, origin=origin)
        if self._sdk is not None:
            return AuthCapturePopupController(self._sdk.runtime, model).ask()
        answer = InteractionService(resolve_renderer=StdinInteractionRenderer).invoke(
            {"kind": "confirm", "prompt": model.notice(), "default": False}
        )
        return not answer["cancelled"] and answer["value"] is True
