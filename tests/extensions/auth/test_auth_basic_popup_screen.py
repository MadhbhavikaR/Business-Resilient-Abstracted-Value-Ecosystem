"""Tests for auth basic popup screen module."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from threading import Event
from types import ModuleType
from typing import Generic, TypeVar


_T = TypeVar("_T")


class _StubComposeResult:
    pass


class _StubInput:
    def __init__(self, value: str = "", **_kwargs) -> None:
        self.value = value
        self.focused = False

    def focus(self) -> None:
        self.focused = True


class _StubStatic:
    def __init__(self, *_args, **_kwargs) -> None:
        self.text = ""

    def update(self, text: str) -> None:
        self.text = text


class _StubVertical:
    def __init__(self, **_kwargs) -> None:
        return None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        del exc_type, exc, tb
        return False


class _StubAuthModePopupScreen(Generic[_T]):
    def __init__(
        self,
        *,
        screen_id: str,
        auth_type: str,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> None:
        self.id = screen_id
        self._auth_type = auth_type
        self._provider = provider.strip() or "provider"
        self._message = message.strip()
        self._result_holder = result_holder
        self._done_event = done_event

    def _feedback(self, text: str) -> None:
        self.last_feedback = text

    def _complete(self, **payload: str) -> bool:
        self.last_complete_payload = payload
        return True


def _screen_text(_element_id: str, default: str) -> str:
    return default


def _screen_placeholder(_element_id: str, default: str) -> str:
    return default


def _load_basic_popup_module():
    module_names = (
        "auth_popup_screens",
        "auth_mode_popup_screen",
        "auth_popup_screen_text_catalog",
    )
    previous = {name: sys.modules.get(name) for name in module_names}

    popup_screens_stub = ModuleType("auth_popup_screens")
    popup_screens_stub.ComposeResult = _StubComposeResult
    popup_screens_stub.Input = _StubInput
    popup_screens_stub.Static = _StubStatic
    popup_screens_stub.Vertical = _StubVertical
    sys.modules["auth_popup_screens"] = popup_screens_stub

    base_stub = ModuleType("auth_mode_popup_screen")
    base_stub._AuthModePopupScreen = _StubAuthModePopupScreen
    sys.modules["auth_mode_popup_screen"] = base_stub

    text_stub = ModuleType("auth_popup_screen_text_catalog")
    text_stub._screen_text = _screen_text
    text_stub._screen_placeholder = _screen_placeholder
    sys.modules["auth_popup_screen_text_catalog"] = text_stub

    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "auth"
        / "src"
        / "auth_basic_popup_screen.py"
    )
    spec = importlib.util.spec_from_file_location("_auth_basic_popup_screen_test", module_path)
    if spec is None or spec.loader is None:
        raise AssertionError("Failed to load auth_basic_popup_screen module spec")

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


_BASIC_MODULE = _load_basic_popup_module()
AuthBasicPopupScreen = _BASIC_MODULE.AuthBasicPopupScreen


class TestAuthBasicPopupScreen:
    """Verify deterministic submit and mount behavior."""

    def test_on_mount_focuses_username_input(self) -> None:
        popup = AuthBasicPopupScreen("provider-a", "", {}, Event())
        username = _StubInput("user")
        password = _StubInput("pass")

        def _query_one(selector: str, _widget_type: object) -> _StubInput:
            if selector == "#auth-mode-username":
                return username
            if selector == "#auth-mode-password":
                return password
            raise AssertionError(f"unexpected selector {selector}")

        popup.query_one = _query_one  # type: ignore[method-assign]

        popup.on_mount()

        assert username.focused is True
        assert password.focused is False

    def test_submit_form_rejects_blank_credentials(self) -> None:
        popup = AuthBasicPopupScreen("provider-a", "", {}, Event())
        username = _StubInput(" ")
        password = _StubInput("secret")

        def _query_one(selector: str, _widget_type: object) -> _StubInput:
            if selector == "#auth-mode-username":
                return username
            if selector == "#auth-mode-password":
                return password
            raise AssertionError(f"unexpected selector {selector}")

        popup.query_one = _query_one  # type: ignore[method-assign]

        result = popup._submit_form()

        assert result is False
        assert popup.last_feedback == "basic auth requires username and password"

    def test_submit_form_trims_and_forwards_credentials(self) -> None:
        popup = AuthBasicPopupScreen("provider-a", "", {}, Event())
        username = _StubInput(" alice ")
        password = _StubInput(" secret ")

        def _query_one(selector: str, _widget_type: object) -> _StubInput:
            if selector == "#auth-mode-username":
                return username
            if selector == "#auth-mode-password":
                return password
            raise AssertionError(f"unexpected selector {selector}")

        popup.query_one = _query_one  # type: ignore[method-assign]

        result = popup._submit_form()

        assert result is True
        assert popup.last_complete_payload == {"username": "alice", "password": "secret"}
