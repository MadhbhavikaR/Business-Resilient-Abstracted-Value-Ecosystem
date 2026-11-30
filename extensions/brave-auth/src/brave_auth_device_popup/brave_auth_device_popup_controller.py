"""Controller for the device-code auth popup workspace screen."""

from __future__ import annotations

from pathlib import Path
from threading import Event
from typing import ClassVar

from brave_tui_sdk.sdk_runtime import TuiSdkRuntime
from brave_auth_device_popup.brave_auth_device_popup_model import (
    CANCELLED_TEXT,
    COPIED_CODE_TEXT,
    COPIED_MESSAGE_TEXT,
    COPIED_URL_TEXT,
    COPY_EMPTY_TEXT,
    AuthDevicePopupModel,
)


class AuthDevicePopupController:
    """Open the device-code screen and handle its copy and cancel actions."""

    KIND: ClassVar[str] = "device"
    SCREEN_ID: ClassVar[str] = "auth-device-screen"
    BSML_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_device_popup.bsml")
    TCSS_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_device_popup.tcss")
    MODEL: ClassVar[type[AuthDevicePopupModel]] = AuthDevicePopupModel
    KEY_BINDINGS: ClassVar[dict[str, str]] = {
        "c": "copy-code",
        "u": "copy-url",
        "m": "copy-message",
        "x": "cancel",
        "escape": "cancel",
    }

    def __init__(
        self,
        runtime: TuiSdkRuntime,
        cancel_event: Event,
        model: AuthDevicePopupModel,
    ) -> None:
        self._runtime = runtime
        self._cancel_event = cancel_event
        self._model = model
        self._finished = False

    @property
    def model(self) -> AuthDevicePopupModel:
        """Return the values shown on the screen."""
        return self._model

    def open(self) -> None:
        """Show the device-code screen in the workspace."""
        self._runtime.open_workspace_screen(
            screen_id=self.SCREEN_ID,
            bsml_path=str(self.BSML_PATH),
            tcss_path=str(self.TCSS_PATH),
            model=self._model.to_placeholders(),
            on_event=self._on_event,
            key_bindings=self.KEY_BINDINGS,
        )

    def close(self) -> None:
        """Close the screen after a finished sign-in flow."""
        self._finished = True
        self._runtime.close_workspace_screen(self.SCREEN_ID)

    def _on_event(self, element_id: str, payload: dict[str, object]) -> None:
        event = str(payload.get("event", ""))
        if element_id == "" and event == "closed":
            if not self._finished:
                self._cancel_event.set()
            return
        if event != "click":
            return
        if element_id == "copy-code":
            self._copy(self._model.user_code, COPIED_CODE_TEXT)
        elif element_id == "copy-url":
            self._copy(self._model.verification_url, COPIED_URL_TEXT)
        elif element_id == "copy-message":
            self._copy(self._model.message, COPIED_MESSAGE_TEXT)
        elif element_id == "cancel":
            self._cancel_event.set()
            self._show_feedback(CANCELLED_TEXT)
            self.close()

    def _copy(self, value: str, success_text: str) -> None:
        text = str(value or "").strip()
        if not text:
            self._show_feedback(COPY_EMPTY_TEXT)
            return
        self._runtime.copy_text_to_clipboard(text)
        self._show_feedback(success_text)

    def _show_feedback(self, feedback: str) -> None:
        self._model = self._model.with_feedback(feedback)
        self._runtime.update_workspace_screen(
            self.SCREEN_ID,
            self._model.to_placeholders(),
        )
