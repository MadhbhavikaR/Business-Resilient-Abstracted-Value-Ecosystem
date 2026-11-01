"""Tests for auth mode popup factory module."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from threading import Event
from types import ModuleType
from typing import Generic, TypeVar


_T = TypeVar("_T")


class _ModalScreen(Generic[_T]):
    pass


class _PopupDouble:
    def __init__(
        self,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> None:
        self.provider = provider
        self.message = message
        self.result_holder = result_holder
        self.done_event = done_event


class _BasicPopup(_PopupDouble):
    pass


class _PatPopup(_PopupDouble):
    pass


class _HeaderPopup(_PopupDouble):
    pass


class _EnvironmentPopup(_PopupDouble):
    pass


class _ClientCredentialsPopup(_PopupDouble):
    pass


def _load_factory_module():
    previous = {name: sys.modules.get(name) for name in (
        "auth_popup_screens",
        "auth_basic_popup_screen",
        "auth_personal_access_token_popup_screen",
        "auth_authorization_header_popup_screen",
        "auth_environment_popup_screen",
        "auth_client_credentials_popup_screen",
    )}

    popup_screens_stub = ModuleType("auth_popup_screens")
    popup_screens_stub.ModalScreen = _ModalScreen
    sys.modules["auth_popup_screens"] = popup_screens_stub

    basic_stub = ModuleType("auth_basic_popup_screen")
    basic_stub.AuthBasicPopupScreen = _BasicPopup
    sys.modules["auth_basic_popup_screen"] = basic_stub

    pat_stub = ModuleType("auth_personal_access_token_popup_screen")
    pat_stub.AuthPersonalAccessTokenPopupScreen = _PatPopup
    sys.modules["auth_personal_access_token_popup_screen"] = pat_stub

    header_stub = ModuleType("auth_authorization_header_popup_screen")
    header_stub.AuthAuthorizationHeaderPopupScreen = _HeaderPopup
    sys.modules["auth_authorization_header_popup_screen"] = header_stub

    env_stub = ModuleType("auth_environment_popup_screen")
    env_stub.AuthEnvironmentPopupScreen = _EnvironmentPopup
    sys.modules["auth_environment_popup_screen"] = env_stub

    cc_stub = ModuleType("auth_client_credentials_popup_screen")
    cc_stub.AuthClientCredentialsPopupScreen = _ClientCredentialsPopup
    sys.modules["auth_client_credentials_popup_screen"] = cc_stub

    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "auth"
        / "src"
        / "auth_mode_popup_factory.py"
    )
    spec = importlib.util.spec_from_file_location("_auth_mode_popup_factory_test", module_path)
    if spec is None or spec.loader is None:
        raise AssertionError("Failed to load auth_mode_popup_factory module spec")

    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    finally:
        for name, old_module in previous.items():
            if old_module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old_module

    return module


_FACTORY_MODULE = _load_factory_module()
AuthModePopupFactory = _FACTORY_MODULE.AuthModePopupFactory
build_auth_mode_popup = _FACTORY_MODULE.build_auth_mode_popup


class TestAuthModePopupFactory:
    """Verify deterministic auth-mode popup routing."""

    def test_routes_supported_auth_modes_to_expected_classes(self) -> None:
        cases = [
            ("basic", _BasicPopup),
            ("personal_access_token", _PatPopup),
            ("authorization_header", _HeaderPopup),
            ("environment", _EnvironmentPopup),
            ("client_credentials", _ClientCredentialsPopup),
        ]

        for auth_type, expected_class in cases:
            result_holder: dict[str, str] = {}
            done_event = Event()
            popup = AuthModePopupFactory.build_auth_mode_popup(
                auth_type=auth_type,
                provider="provider-a",
                message="message-a",
                result_holder=result_holder,
                done_event=done_event,
            )

            assert isinstance(popup, expected_class)
            assert popup.provider == "provider-a"
            assert popup.message == "message-a"
            assert popup.result_holder is result_holder
            assert popup.done_event is done_event

    def test_routes_bearer_alias_to_authorization_header(self) -> None:
        popup = AuthModePopupFactory.build_auth_mode_popup(
            auth_type="bearer",
            provider="provider-b",
            message="message-b",
            result_holder={},
            done_event=Event(),
        )

        assert isinstance(popup, _HeaderPopup)

    def test_unknown_mode_defaults_to_authorization_header(self) -> None:
        popup = AuthModePopupFactory.build_auth_mode_popup(
            auth_type="unexpected-mode",
            provider="provider-c",
            message="message-c",
            result_holder={},
            done_event=Event(),
        )

        assert isinstance(popup, _HeaderPopup)

    def test_module_level_build_alias_uses_same_routing(self) -> None:
        popup = build_auth_mode_popup(
            auth_type="basic",
            provider="provider-d",
            message="message-d",
            result_holder={},
            done_event=Event(),
        )

        assert isinstance(popup, _BasicPopup)
