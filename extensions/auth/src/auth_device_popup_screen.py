"""Device-code popup screen."""

from __future__ import annotations

from threading import Event

from auth_popup_screens import ComposeResult, Key, ModalScreen, Static, Vertical

from auth_popup_screen_text_catalog import _screen_text


class AuthDevicePopupScreen(ModalScreen[None]):
    """Show device-code instructions and allow cancellation/copy actions."""

    def __init__(
        self,
        title: str,
        message: str,
        cancel_event: Event,
        user_code: str = "",
        verification_url: str = "",
    ) -> None:
        super().__init__(id="auth-device-popup")
        self._title = title.strip() or _screen_text("auth-device-popup-title", "Auth Device Code")
        self._message = str(message or "").strip()
        self._cancel_event = cancel_event
        self._user_code = user_code.strip()
        self._verification_url = verification_url.strip()

    @property
    def message_text(self) -> str:
        return self._message

    def compose(self) -> ComposeResult:
        hint = _screen_text(
            "auth-device-popup-hint",
            "C: copy code | U: copy URL | M: copy message | X: cancel | Esc: close",
        )
        body = self._message or _screen_text(
            "auth-device-popup-empty-body",
            "No device-code message available.",
        )
        code_text = self._user_code or _screen_text(
            "auth-device-popup-empty-code",
            "(code unavailable)",
        )
        url_text = self._verification_url or _screen_text(
            "auth-device-popup-empty-url",
            "(URL unavailable)",
        )

        with Vertical(id="auth-device-popup"):
            yield Static(self._title, id="auth-device-popup-title")
            yield Static(hint, id="auth-device-popup-hint")
            yield Static(_screen_text("auth-device-popup-code-label", "DEVICE CODE"))
            yield Static(code_text, id="auth-device-popup-code")
            yield Static(_screen_text("auth-device-popup-url-label", "VERIFICATION URL"))
            yield Static(url_text, id="auth-device-popup-url")
            yield Static(body, id="auth-device-popup-body")
            yield Static("", id="auth-device-popup-feedback")

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if key in {"escape", "x"}:
            self._cancel_event.set()
            self._feedback(
                _screen_text(
                    "auth-device-popup-cancelled",
                    "auth flow cancellation requested",
                )
            )
            if key == "escape":
                self.dismiss(None)
            event.stop()
            return

        if key == "c":
            self._copy_text(
                self._user_code,
                _screen_text("auth-device-popup-copied-code", "copied device code"),
            )
            event.stop()
            return

        if key == "u":
            self._copy_text(
                self._verification_url,
                _screen_text("auth-device-popup-copied-url", "copied verification URL"),
            )
            event.stop()
            return

        if key == "m":
            self._copy_text(
                self._message,
                _screen_text("auth-device-popup-copied-message", "copied popup instructions"),
            )
            event.stop()

    def _copy_text(self, value: str, success_message: str) -> None:
        text_value = str(value or "").strip()
        if not text_value:
            self._feedback(
                _screen_text(
                    "auth-device-popup-copy-empty",
                    "nothing available to copy",
                )
            )
            return

        app = self.app
        if app is None:
            self._feedback(
                _screen_text(
                    "auth-device-popup-copy-unavailable",
                    "clipboard unavailable in this runtime",
                )
            )
            return

        copy_fn = getattr(app, "copy_to_clipboard", None)
        if not callable(copy_fn):
            self._feedback(
                _screen_text(
                    "auth-device-popup-copy-unavailable",
                    "clipboard unavailable in this runtime",
                )
            )
            return

        copy_fn(text_value)
        self._feedback(success_message)

    def _feedback(self, text: str) -> None:
        self.query_one("#auth-device-popup-feedback", Static).update(text)
        app = self.app
        if app is None:
            return
        set_footer_message = getattr(app, "set_footer_message", None)
        if callable(set_footer_message):
            set_footer_message(text)
