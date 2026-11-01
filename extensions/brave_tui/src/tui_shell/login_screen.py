"""Masked login screen for runtime master key entry."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.events import Key
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Input, Static
from tui_breadcrumbs.breadcrumb import Breadcrumb
from tui_shell.activity_screens_contract import screen_text
from tui_shell.screen_asset_loader import load_screen_css


class LoginScreen(ModalScreen[None]):
    """Collects runtime master key with optional confirmation."""

    DEFAULT_CSS = load_screen_css("login_screen.tcss")

    class Submitted(Message):
        """Raised when the user submits master key input."""

        def __init__(self, master_key: str, confirmation: str | None) -> None:
            super().__init__()
            self.master_key = master_key
            self.confirmation = confirmation

    def __init__(self, requires_confirmation: bool) -> None:
        super().__init__(id="login-page")
        self._requires_confirmation = bool(requires_confirmation)
        self._dismiss_key = screen_text("login-key-dismiss", "b").strip().lower() or "b"

    def compose(self) -> ComposeResult:
        yield Breadcrumb(
            screen_text("login-breadcrumb-primary", "Security"),
            screen_text("login-breadcrumb-secondary", "Master Key"),
            id="login-page-breadcrumb",
        )
        yield Static(screen_text("login-title", "Master Key Login"), id="login-page-title")
        yield Static(
            screen_text(
                "login-warning",
                "Keep this key safe. There is no recovery path if it is lost.",
            ),
            id="login-page-warning",
        )
        yield Input(
            placeholder=screen_text("login-key-placeholder", "Enter master key"),
            password=True,
            id="login-page-key",
        )
        if self._requires_confirmation:
            yield Input(
                placeholder=screen_text("login-confirm-placeholder", "Confirm master key"),
                password=True,
                id="login-page-confirm",
            )
        yield Static(
            screen_text("login-hint", "Press Enter to continue, Esc/B to cancel."),
            id="login-page-hint",
        )
        yield Static("", id="login-page-message")

    def on_mount(self) -> None:
        self._fit_workspace_bounds()
        self.call_after_refresh(self._fit_workspace_bounds)
        self.query_one("#login-page-key", Input).focus()

    def on_key(self, event: Key) -> None:
        if event.key.lower() in {"escape", self._dismiss_key}:
            self.dismiss(None)
            event.stop()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "login-page-key" and self._requires_confirmation:
            self.query_one("#login-page-confirm", Input).focus()
            return

        master_key = self._master_key_value()
        if not master_key:
            self._show_message(screen_text("login-error-empty-key", "master key cannot be empty"))
            return

        confirmation = self._validated_confirmation(master_key)
        if self._requires_confirmation and confirmation is None:
            return

        self.post_message(self.Submitted(master_key, confirmation))
        self.dismiss(None)

    def _master_key_value(self) -> str:
        return self.query_one("#login-page-key", Input).value.strip()

    def _confirmation_value(self) -> str:
        return self.query_one("#login-page-confirm", Input).value.strip()

    def _validated_confirmation(self, master_key: str) -> str | None:
        if not self._requires_confirmation:
            return None
        confirmation = self._confirmation_value()
        if not confirmation:
            self._show_message(
                screen_text("login-error-confirm-required", "confirmation is required")
            )
            return None
        if confirmation != master_key:
            self._show_message(
                screen_text("login-error-confirm-mismatch", "confirmation does not match")
            )
            return None
        return confirmation

    def _show_message(self, message: str) -> None:
        self.query_one("#login-page-message", Static).update(message)

    def _fit_workspace_bounds(self) -> None:
        fit_modal_bounds = getattr(self.app, "_fit_workspace_modal_bounds", None)
        if callable(fit_modal_bounds):
            fit_modal_bounds(self)
        workspace_padding = getattr(self.app, "_workspace_modal_padding", None)
        if callable(workspace_padding):
            padding = workspace_padding()
            if padding is not None:
                self.styles.padding = padding
