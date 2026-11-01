"""Authorization header popup screen."""

from __future__ import annotations

from threading import Event

from auth_popup_screens import ComposeResult, Input, Static, Vertical

from auth_mode_popup_screen import _AuthModePopupScreen
from auth_popup_screen_text_catalog import _screen_placeholder, _screen_text


class AuthAuthorizationHeaderPopupScreen(_AuthModePopupScreen):
    """Collect a full Authorization header value."""

    def __init__(
        self,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> None:
        super().__init__(
            screen_id="auth-authorization-header-popup",
            auth_type="authorization_header",
            provider=provider,
            message=message,
            result_holder=result_holder,
            done_event=done_event,
        )

    def compose(self) -> ComposeResult:
        with Vertical(id="auth-mode-popup"):
            yield Static(
                (
                    f"{_screen_text('auth-authorization-header-title', 'Authorization Header')}: "
                    f"{self._provider}"
                ),
                id="auth-mode-title",
            )
            yield Static(
                _screen_text("auth-authorization-header-hint", "Submit: Enter | Cancel: Esc")
            )
            yield Static(
                self._message
                or _screen_text(
                    "auth-authorization-header-message",
                    "Provide the full Authorization header value (for example, Bearer <token>).",
                ),
                id="auth-mode-message",
            )
            yield Input(
                placeholder=_screen_placeholder(
                    "auth-authorization-header-value",
                    "Authorization header value",
                ),
                password=True,
                id="auth-mode-authorization-header",
            )
            yield Static("", id="auth-mode-feedback")

    def on_mount(self) -> None:
        self.query_one("#auth-mode-authorization-header", Input).focus()

    def _submit_form(self) -> bool:
        header = self.query_one("#auth-mode-authorization-header", Input).value.strip()
        if not header:
            self._feedback(
                _screen_text(
                    "auth-authorization-header-error-required",
                    "authorization header value is required",
                )
            )
            return False
        return self._complete(authorization_header=header)
