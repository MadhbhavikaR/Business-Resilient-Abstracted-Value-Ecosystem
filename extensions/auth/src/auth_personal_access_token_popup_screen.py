"""Personal access token popup screen."""

from __future__ import annotations

from threading import Event

from auth_popup_screens import ComposeResult, Input, Static, Vertical

from auth_mode_popup_screen import _AuthModePopupScreen
from auth_popup_screen_text_catalog import _screen_placeholder, _screen_text


class AuthPersonalAccessTokenPopupScreen(_AuthModePopupScreen):
    """Collect personal access token input."""

    def __init__(
        self,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> None:
        super().__init__(
            screen_id="auth-personal-access-token-popup",
            auth_type="personal_access_token",
            provider=provider,
            message=message,
            result_holder=result_holder,
            done_event=done_event,
        )

    def compose(self) -> ComposeResult:
        with Vertical(id="auth-mode-popup"):
            yield Static(
                f"{_screen_text('auth-pat-title', 'Personal Access Token')}: {self._provider}",
                id="auth-mode-title",
            )
            yield Static(_screen_text("auth-pat-hint", "Submit: Enter | Cancel: Esc"))
            yield Static(
                self._message
                or _screen_text(
                    "auth-pat-message",
                    "Provide a personal access token for this provider.",
                ),
                id="auth-mode-message",
            )
            yield Input(
                placeholder=_screen_placeholder("auth-pat-token", "Personal access token"),
                password=True,
                id="auth-mode-token",
            )
            yield Static("", id="auth-mode-feedback")

    def on_mount(self) -> None:
        self.query_one("#auth-mode-token", Input).focus()

    def _submit_form(self) -> bool:
        token = self.query_one("#auth-mode-token", Input).value.strip()
        if not token:
            self._feedback(
                _screen_text("auth-pat-error-required", "personal access token is required")
            )
            return False
        return self._complete(token=token)
