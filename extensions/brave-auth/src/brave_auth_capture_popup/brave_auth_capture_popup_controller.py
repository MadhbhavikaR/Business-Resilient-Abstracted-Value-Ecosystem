"""Controller for the bearer-token capture consent popup."""

from __future__ import annotations

from pathlib import Path
from threading import Event
from typing import ClassVar

from brave_tui_sdk.sdk_runtime import TuiSdkRuntime

from brave_auth_capture_popup.brave_auth_capture_popup_model import AuthCapturePopupModel


class AuthCapturePopupController:
    """Show the consent screen and return the user's answer."""

    KIND: ClassVar[str] = "capture"
    SCREEN_ID: ClassVar[str] = "auth-capture-screen"
    BSML_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_capture_popup.bsml")
    TCSS_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_capture_popup.tcss")
    MODEL: ClassVar[type[AuthCapturePopupModel]] = AuthCapturePopupModel
    KEY_BINDINGS: ClassVar[dict[str, str]] = {
        "y": "allow",
        "n": "decline",
        "escape": "decline",
    }

    def __init__(self, runtime: TuiSdkRuntime, model: AuthCapturePopupModel) -> None:
        self._runtime = runtime
        self._model = model
        self._decided = Event()
        self._allowed = False
        self._closed_by_user = False

    def ask(self) -> bool:
        """Open the screen, wait for the answer, and return True only for an allow."""
        self._runtime.open_workspace_screen(
            screen_id=self.SCREEN_ID,
            bsml_path=str(self.BSML_PATH),
            tcss_path=str(self.TCSS_PATH),
            model=self._model.to_placeholders(),
            on_event=self._on_event,
            key_bindings=self.KEY_BINDINGS,
        )
        try:
            self._decided.wait()
        finally:
            if not self._closed_by_user:
                self._runtime.close_workspace_screen(self.SCREEN_ID)
        return self._allowed

    def _on_event(self, element_id: str, payload: dict[str, object]) -> None:
        event = str(payload.get("event", ""))
        if element_id == "" and event == "closed":
            self._closed_by_user = True
            self._decide(allowed=False)
            return
        if event != "click":
            return
        if element_id == "allow":
            self._decide(allowed=True)
        elif element_id == "decline":
            self._decide(allowed=False)

    def _decide(self, allowed: bool) -> None:
        self._allowed = allowed
        self._decided.set()
