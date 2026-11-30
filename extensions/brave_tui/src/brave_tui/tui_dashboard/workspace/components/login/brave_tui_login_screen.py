"""Masked login screen for runtime master key entry."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Input, Static
from brave_tui_sdk.bsml_screen_contract import BsmlScreenContract
from brave_tui_sdk.screen_components.breadcrump.breadcrump_screen import Breadcrumb

_SCREEN_CONTRACT = BsmlScreenContract.from_screen_file(__file__)
_SCREEN_CONFIG_ID = "login-screen-content"


def required_screen_text(element_id: str) -> str:
    return _SCREEN_CONTRACT.screen_text_required(element_id)


def screen_attr(attr_name: str, default: str = "") -> str:
    return _SCREEN_CONTRACT.screen_attr(_SCREEN_CONFIG_ID, attr_name, default)


class LoginScreen(ModalScreen[None]):
    """Collects runtime master key with optional confirmation."""

    covers_app_screen = True
    DEFAULT_CSS = _SCREEN_CONTRACT.required_css_text()

    class Submitted(Message):
        """Raised when the user submits master key input."""

        def __init__(self, master_key: str, confirmation: str | None, screen: "LoginScreen") -> None:
            super().__init__()
            self.master_key = master_key
            self.confirmation = confirmation
            self.screen = screen

    def __init__(
        self,
        requires_confirmation: bool,
        *,
        locked: bool = False,
        config_overrides: dict[str, str] | None = None,
    ) -> None:
        super().__init__(id="login-page")
        self._requires_confirmation = bool(requires_confirmation)
        self._locked = bool(locked)
        self._config_overrides = dict(config_overrides or {})
        self._escape_key = self._config_value("data-key-escape", "escape").strip().lower()

    def compose(self) -> ComposeResult:
        with Vertical(id="brave-tui-login-page-viewport"):
            with Vertical(id="brave-tui-login-page-panel"):
                yield Breadcrumb(
                    required_screen_text("login-breadcrumb-primary"),
                    required_screen_text("login-breadcrumb-secondary"),
                    widget_id="brave-tui-login-page-breadcrumb",
                )
                yield Static(required_screen_text("login-title"), id="brave-tui-login-page-title")
                yield Static(
                    required_screen_text("login-warning"),
                    id="brave-tui-login-page-warning",
                )
                yield Input(
                    placeholder=required_screen_text("login-key-placeholder"),
                    password=True,
                    id="brave-tui-login-page-key",
                )
                if self._requires_confirmation:
                    yield Input(
                        placeholder=required_screen_text("login-confirm-placeholder"),
                        password=True,
                        id="brave-tui-login-page-confirm",
                    )
                yield Static(
                    required_screen_text("login-hint"),
                    id="brave-tui-login-page-hint",
                )
                yield Static("", id="brave-tui-login-page-message")

    def on_mount(self) -> None:
        self.query_one("#brave-tui-login-page-key", Input).focus()

    def on_key(self, event: Key) -> None:
        # A locked screen closes only after a correct master key. Typed
        # characters bubble here too, so the dismiss key must not close it.
        if self._locked:
            return
        if event.key.lower() == self._escape_key:
            self.dismiss(None)
            event.stop()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "brave-tui-login-page-key" and self._requires_confirmation:
            self.query_one("#brave-tui-login-page-confirm", Input).focus()
            return

        master_key = self._master_key_value()
        if not master_key:
            self._show_message(required_screen_text("login-error-empty-key"))
            return

        confirmation = self._validated_confirmation(master_key)
        if self._requires_confirmation and confirmation is None:
            return

        self.post_message(self.Submitted(master_key, confirmation, self))
        if not self._locked:
            self.dismiss(None)

    def apply_result(self, *, unlocked: bool, message: str) -> None:
        """Close after a correct key. Keep the locked prompt open and show the error otherwise."""
        if not self._locked:
            return
        if unlocked:
            self.dismiss(None)
            return
        self.query_one("#brave-tui-login-page-key", Input).value = ""
        self._show_message(message)

    def _master_key_value(self) -> str:
        return self.query_one("#brave-tui-login-page-key", Input).value.strip()

    def _confirmation_value(self) -> str:
        return self.query_one("#brave-tui-login-page-confirm", Input).value.strip()

    def _validated_confirmation(self, master_key: str) -> str | None:
        if not self._requires_confirmation:
            return None
        confirmation = self._confirmation_value()
        if not confirmation:
            self._show_message(required_screen_text("login-error-confirm-required"))
            return None
        if confirmation != master_key:
            self._show_message(required_screen_text("login-error-confirm-mismatch"))
            return None
        return confirmation

    def _show_message(self, message: str) -> None:
        self.query_one("#brave-tui-login-page-message", Static).update(message)

    def _config_value(self, attr_name: str, default: str) -> str:
        override = self._config_overrides.get(attr_name, "").strip()
        if override:
            return override
        value = screen_attr(attr_name, default).strip()
        return value if value else default
