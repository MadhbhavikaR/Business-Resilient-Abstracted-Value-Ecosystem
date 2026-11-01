"""Auth-owned TUI popup screens used by interactive token flows."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key
from textual.screen import ModalScreen
from textual.widgets import Input, Static

from auth_authorization_header_popup_screen import AuthAuthorizationHeaderPopupScreen
from auth_basic_popup_screen import AuthBasicPopupScreen
from auth_client_credentials_popup_screen import AuthClientCredentialsPopupScreen
from auth_device_popup_screen import AuthDevicePopupScreen
from auth_environment_popup_screen import AuthEnvironmentPopupScreen
from auth_mode_popup_factory import AuthModePopupFactory, build_auth_mode_popup
from auth_mode_popup_screen import _AuthModePopupScreen
from auth_personal_access_token_popup_screen import AuthPersonalAccessTokenPopupScreen
from auth_popup_screen_text_catalog import (
    AuthPopupScreenTextCatalog,
    _bsml_values,
    _screen_placeholder,
    _screen_text,
)

__all__ = [
    "AuthAuthorizationHeaderPopupScreen",
    "AuthBasicPopupScreen",
    "AuthClientCredentialsPopupScreen",
    "AuthDevicePopupScreen",
    "AuthEnvironmentPopupScreen",
    "AuthModePopupFactory",
    "AuthPersonalAccessTokenPopupScreen",
    "AuthPopupScreenTextCatalog",
    "ComposeResult",
    "Input",
    "Key",
    "ModalScreen",
    "Static",
    "Vertical",
    "_AuthModePopupScreen",
    "_bsml_values",
    "_screen_placeholder",
    "_screen_text",
    "build_auth_mode_popup",
]
