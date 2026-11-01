"""Tests for auth popup screens aggregator module."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from types import ModuleType


class _StubComposeResult:
    pass


class _StubVertical:
    pass


class _StubKey:
    pass


class _StubModalScreen:
    pass


class _StubInput:
    pass


class _StubStatic:
    pass


class _StubAuthorizationHeaderPopupScreen:
    pass


class _StubBasicPopupScreen:
    pass


class _StubClientCredentialsPopupScreen:
    pass


class _StubDevicePopupScreen:
    pass


class _StubEnvironmentPopupScreen:
    pass


class _StubAuthModePopupScreen:
    pass


class _StubPersonalAccessTokenPopupScreen:
    pass


class _StubAuthPopupScreenTextCatalog:
    pass


class _StubAuthModePopupFactory:
    pass


def _stub_build_auth_mode_popup():
    return "stub-popup"


def _stub_bsml_values():
    return {"stub": "value"}


def _stub_screen_placeholder(_element_id: str, default: str) -> str:
    return default


def _stub_screen_text(_element_id: str, default: str) -> str:
    return default


def _load_popup_screens_module():
    module_names = (
        "textual",
        "textual.app",
        "textual.containers",
        "textual.events",
        "textual.screen",
        "textual.widgets",
        "auth_authorization_header_popup_screen",
        "auth_basic_popup_screen",
        "auth_client_credentials_popup_screen",
        "auth_device_popup_screen",
        "auth_environment_popup_screen",
        "auth_mode_popup_factory",
        "auth_mode_popup_screen",
        "auth_personal_access_token_popup_screen",
        "auth_popup_screen_text_catalog",
    )
    previous = {name: sys.modules.get(name) for name in module_names}

    textual_stub = ModuleType("textual")
    sys.modules["textual"] = textual_stub

    textual_app_stub = ModuleType("textual.app")
    textual_app_stub.ComposeResult = _StubComposeResult
    sys.modules["textual.app"] = textual_app_stub

    textual_containers_stub = ModuleType("textual.containers")
    textual_containers_stub.Vertical = _StubVertical
    sys.modules["textual.containers"] = textual_containers_stub

    textual_events_stub = ModuleType("textual.events")
    textual_events_stub.Key = _StubKey
    sys.modules["textual.events"] = textual_events_stub

    textual_screen_stub = ModuleType("textual.screen")
    textual_screen_stub.ModalScreen = _StubModalScreen
    sys.modules["textual.screen"] = textual_screen_stub

    textual_widgets_stub = ModuleType("textual.widgets")
    textual_widgets_stub.Input = _StubInput
    textual_widgets_stub.Static = _StubStatic
    sys.modules["textual.widgets"] = textual_widgets_stub

    authorization_header_stub = ModuleType("auth_authorization_header_popup_screen")
    authorization_header_stub.AuthAuthorizationHeaderPopupScreen = (
        _StubAuthorizationHeaderPopupScreen
    )
    sys.modules["auth_authorization_header_popup_screen"] = authorization_header_stub

    basic_stub = ModuleType("auth_basic_popup_screen")
    basic_stub.AuthBasicPopupScreen = _StubBasicPopupScreen
    sys.modules["auth_basic_popup_screen"] = basic_stub

    client_credentials_stub = ModuleType("auth_client_credentials_popup_screen")
    client_credentials_stub.AuthClientCredentialsPopupScreen = _StubClientCredentialsPopupScreen
    sys.modules["auth_client_credentials_popup_screen"] = client_credentials_stub

    device_stub = ModuleType("auth_device_popup_screen")
    device_stub.AuthDevicePopupScreen = _StubDevicePopupScreen
    sys.modules["auth_device_popup_screen"] = device_stub

    environment_stub = ModuleType("auth_environment_popup_screen")
    environment_stub.AuthEnvironmentPopupScreen = _StubEnvironmentPopupScreen
    sys.modules["auth_environment_popup_screen"] = environment_stub

    factory_stub = ModuleType("auth_mode_popup_factory")
    factory_stub.AuthModePopupFactory = _StubAuthModePopupFactory
    factory_stub.build_auth_mode_popup = _stub_build_auth_mode_popup
    sys.modules["auth_mode_popup_factory"] = factory_stub

    mode_popup_stub = ModuleType("auth_mode_popup_screen")
    mode_popup_stub._AuthModePopupScreen = _StubAuthModePopupScreen
    sys.modules["auth_mode_popup_screen"] = mode_popup_stub

    personal_access_stub = ModuleType("auth_personal_access_token_popup_screen")
    personal_access_stub.AuthPersonalAccessTokenPopupScreen = (
        _StubPersonalAccessTokenPopupScreen
    )
    sys.modules["auth_personal_access_token_popup_screen"] = personal_access_stub

    catalog_stub = ModuleType("auth_popup_screen_text_catalog")
    catalog_stub.AuthPopupScreenTextCatalog = _StubAuthPopupScreenTextCatalog
    catalog_stub._bsml_values = _stub_bsml_values
    catalog_stub._screen_placeholder = _stub_screen_placeholder
    catalog_stub._screen_text = _stub_screen_text
    sys.modules["auth_popup_screen_text_catalog"] = catalog_stub

    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "auth"
        / "src"
        / "auth_popup_screens.py"
    )
    spec = importlib.util.spec_from_file_location("_auth_popup_screens_test", module_path)
    if spec is None or spec.loader is None:
        raise AssertionError("Failed to load auth_popup_screens module spec")

    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    finally:
        for name, old in previous.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old

    return module


_POPUP_SCREENS_MODULE = _load_popup_screens_module()


class TestAuthPopupScreens:
    """Verify exported popup-screen module contract."""

    def test_all_contains_expected_export_names(self) -> None:
        expected_names = {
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
        }
        assert set(_POPUP_SCREENS_MODULE.__all__) == expected_names

    def test_exports_are_wired_to_dependency_symbols(self) -> None:
        assert (
            _POPUP_SCREENS_MODULE.AuthAuthorizationHeaderPopupScreen
            is _StubAuthorizationHeaderPopupScreen
        )
        assert _POPUP_SCREENS_MODULE.AuthBasicPopupScreen is _StubBasicPopupScreen
        assert (
            _POPUP_SCREENS_MODULE.AuthClientCredentialsPopupScreen
            is _StubClientCredentialsPopupScreen
        )
        assert _POPUP_SCREENS_MODULE.AuthDevicePopupScreen is _StubDevicePopupScreen
        assert _POPUP_SCREENS_MODULE.AuthEnvironmentPopupScreen is _StubEnvironmentPopupScreen
        assert _POPUP_SCREENS_MODULE.AuthModePopupFactory is _StubAuthModePopupFactory
        assert (
            _POPUP_SCREENS_MODULE.AuthPersonalAccessTokenPopupScreen
            is _StubPersonalAccessTokenPopupScreen
        )
        assert _POPUP_SCREENS_MODULE.AuthPopupScreenTextCatalog is _StubAuthPopupScreenTextCatalog
        assert _POPUP_SCREENS_MODULE.ComposeResult is _StubComposeResult
        assert _POPUP_SCREENS_MODULE.Vertical is _StubVertical
        assert _POPUP_SCREENS_MODULE.Key is _StubKey
        assert _POPUP_SCREENS_MODULE.ModalScreen is _StubModalScreen
        assert _POPUP_SCREENS_MODULE.Input is _StubInput
        assert _POPUP_SCREENS_MODULE.Static is _StubStatic
        assert _POPUP_SCREENS_MODULE._AuthModePopupScreen is _StubAuthModePopupScreen
        assert _POPUP_SCREENS_MODULE._bsml_values is _stub_bsml_values
        assert _POPUP_SCREENS_MODULE._screen_placeholder is _stub_screen_placeholder
        assert _POPUP_SCREENS_MODULE._screen_text is _stub_screen_text
        assert _POPUP_SCREENS_MODULE.build_auth_mode_popup is _stub_build_auth_mode_popup
