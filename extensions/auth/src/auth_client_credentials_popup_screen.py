"""Client credentials popup screen."""

from __future__ import annotations

from threading import Event

from auth_popup_screens import ComposeResult, Static, Vertical

from auth_mode_popup_screen import _AuthModePopupScreen
from auth_popup_screen_text_catalog import _screen_text


class AuthClientCredentialsPopupScreen(_AuthModePopupScreen):
    """Acknowledge machine-to-machine auth mode selection."""

    def __init__(
        self,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> None:
        super().__init__(
            screen_id="auth-client-credentials-popup",
            auth_type="client_credentials",
            provider=provider,
            message=message,
            result_holder=result_holder,
            done_event=done_event,
        )

    def compose(self) -> ComposeResult:
        with Vertical(id="auth-mode-popup"):
            yield Static(
                (
                    f"{_screen_text('auth-client-credentials-title', 'Client Credentials')}: "
                    f"{self._provider}"
                ),
                id="auth-mode-title",
            )
            yield Static(
                _screen_text("auth-client-credentials-hint", "Submit: Enter | Cancel: Esc")
            )
            yield Static(
                self._message
                or _screen_text(
                    "auth-client-credentials-message",
                    "Client credentials auth uses configured client_id + secret "
                    "from secrets store."
                ),
                id="auth-mode-message",
            )
            yield Static("", id="auth-mode-feedback")

    def on_mount(self) -> None:
        self.query_one("#auth-mode-popup", Vertical).focus()

    def _submit_form(self) -> bool:
        return self._complete()
