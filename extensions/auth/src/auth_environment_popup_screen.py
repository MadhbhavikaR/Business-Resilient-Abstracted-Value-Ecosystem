"""Environment credentials popup screen."""

from __future__ import annotations

from threading import Event

from auth_popup_screens import ComposeResult, Static, Vertical

from auth_mode_popup_screen import _AuthModePopupScreen
from auth_popup_screen_text_catalog import _screen_text


class AuthEnvironmentPopupScreen(_AuthModePopupScreen):
    """Explain environment-mode auth and collect optional env variable overrides."""

    def __init__(
        self,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> None:
        super().__init__(
            screen_id="auth-environment-popup",
            auth_type="environment",
            provider=provider,
            message=message,
            result_holder=result_holder,
            done_event=done_event,
        )

    def compose(self) -> ComposeResult:
        with Vertical(id="auth-mode-popup"):
            yield Static(
                (
                    f"{_screen_text('auth-environment-title', 'Environment Credentials')}: "
                    f"{self._provider}"
                ),
                id="auth-mode-title",
            )
            yield Static(_screen_text("auth-environment-hint", "Submit: Enter | Cancel: Esc"))
            yield Static(
                self._message
                or _screen_text(
                    "auth-environment-message",
                    "Credentials will be read from environment variables at request time.",
                ),
                id="auth-mode-message",
            )
            yield Static(
                _screen_text(
                    "auth-environment-vars",
                    "Default vars: BRAVE_AUTH__<PROVIDER>__AUTHORIZATION_HEADER or "
                    "BRAVE_AUTH__<PROVIDER>__TOKEN or BRAVE_AUTH__<PROVIDER>__USERNAME/PASSWORD",
                ),
                id="auth-mode-environment-vars",
            )
            yield Static("", id="auth-mode-feedback")

    def on_mount(self) -> None:
        self.query_one("#auth-mode-popup", Vertical).focus()

    def _submit_form(self) -> bool:
        return self._complete()
