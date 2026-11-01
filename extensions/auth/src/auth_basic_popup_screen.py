"""Basic auth popup screen."""

from __future__ import annotations

from threading import Event

from auth_popup_screens import ComposeResult, Input, Static, Vertical

from auth_mode_popup_screen import _AuthModePopupScreen
from auth_popup_screen_text_catalog import _screen_placeholder, _screen_text


class AuthBasicPopupScreen(_AuthModePopupScreen):
    """Collect username/password for HTTP basic auth."""

    def __init__(
        self,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> None:
        super().__init__(
            screen_id="auth-basic-popup",
            auth_type="basic",
            provider=provider,
            message=message,
            result_holder=result_holder,
            done_event=done_event,
        )

    def compose(self) -> ComposeResult:
        with Vertical(id="auth-mode-popup"):
            yield Static(
                f"{_screen_text('auth-basic-title', 'Basic Authentication')}: {self._provider}",
                id="auth-mode-title",
            )
            yield Static(_screen_text("auth-basic-hint", "Submit: Enter | Cancel: Esc"))
            yield Static(
                self._message
                or _screen_text(
                    "auth-basic-message",
                    "Provide username and password for basic authentication.",
                ),
                id="auth-mode-message",
            )
            yield Input(
                placeholder=_screen_placeholder(
                    "auth-basic-username",
                    "Username",
                ),
                id="auth-mode-username",
            )
            yield Input(
                placeholder=_screen_placeholder("auth-basic-password", "Password"),
                password=True,
                id="auth-mode-password",
            )
            yield Static("", id="auth-mode-feedback")

    def on_mount(self) -> None:
        self.query_one("#auth-mode-username", Input).focus()

    def _submit_form(self) -> bool:
        username = self.query_one("#auth-mode-username", Input).value.strip()
        password = self.query_one("#auth-mode-password", Input).value.strip()
        if not username or not password:
            self._feedback(
                _screen_text(
                    "auth-basic-error-required",
                    "basic auth requires username and password",
                )
            )
            return False
        return self._complete(username=username, password=password)
