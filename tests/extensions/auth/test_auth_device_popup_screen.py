"""Tests for auth device popup screen module."""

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


class _StubKey:
    def __init__(self, key: str) -> None:
        self.key = key
        self.stopped = False

    def stop(self) -> None:
        self.stopped = True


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


class _StubModalScreen(Generic[_T]):
    def __init__(self, *, id: str) -> None:
        self.id = id
        self.app = None
        self.dismissed = "__unset__"

    def dismiss(self, result: _T) -> None:
        self.dismissed = result


def _screen_text(_element_id: str, default: str) -> str:
    return default


def _load_device_popup_module():
    module_names = ("auth_popup_screens", "auth_popup_screen_text_catalog")
    previous = {name: sys.modules.get(name) for name in module_names}

    popup_screens_stub = ModuleType("auth_popup_screens")
    popup_screens_stub.ComposeResult = _StubComposeResult
    popup_screens_stub.Key = _StubKey
    popup_screens_stub.ModalScreen = _StubModalScreen
    popup_screens_stub.Static = _StubStatic
    popup_screens_stub.Vertical = _StubVertical
    sys.modules["auth_popup_screens"] = popup_screens_stub

    text_stub = ModuleType("auth_popup_screen_text_catalog")
    text_stub._screen_text = _screen_text
    sys.modules["auth_popup_screen_text_catalog"] = text_stub

    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "auth"
        / "src"
        / "auth_device_popup_screen.py"
    )
    spec = importlib.util.spec_from_file_location("_auth_device_popup_screen_test", module_path)
    if spec is None or spec.loader is None:
        raise AssertionError("Failed to load auth_device_popup_screen module spec")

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


_DEVICE_MODULE = _load_device_popup_module()
AuthDevicePopupScreen = _DEVICE_MODULE.AuthDevicePopupScreen


class _StubApp:
    def __init__(self) -> None:
        self.footer_messages: list[str] = []

    def set_footer_message(self, text: str) -> None:
        self.footer_messages.append(text)


class TestAuthDevicePopupScreen:
    """Verify deterministic keyboard and copy behavior."""

    def test_message_text_returns_normalized_message(self) -> None:
        popup = AuthDevicePopupScreen("Title", "  message-body  ", Event())

        assert popup.message_text == "message-body"

    def test_escape_key_requests_cancel_and_dismisses(self) -> None:
        cancel_event = Event()
        popup = AuthDevicePopupScreen("Title", "msg", cancel_event)
        feedback = _StubStatic()
        popup.app = _StubApp()

        def _query_one(selector: str, _widget_type: object) -> _StubStatic:
            assert selector == "#auth-device-popup-feedback"
            return feedback

        popup.query_one = _query_one  # type: ignore[method-assign]

        key_event = _StubKey("escape")
        popup.on_key(key_event)

        assert cancel_event.is_set() is True
        assert feedback.text == "auth flow cancellation requested"
        assert popup.dismissed is None
        assert key_event.stopped is True

    def test_copy_text_reports_empty_value(self) -> None:
        popup = AuthDevicePopupScreen("Title", "msg", Event())
        feedback = _StubStatic()
        app = _StubApp()
        popup.app = app

        def _query_one(selector: str, _widget_type: object) -> _StubStatic:
            assert selector == "#auth-device-popup-feedback"
            return feedback

        popup.query_one = _query_one  # type: ignore[method-assign]

        popup._copy_text("   ", "unused")

        assert feedback.text == "nothing available to copy"
        assert app.footer_messages[-1] == "nothing available to copy"

    def test_copy_text_reports_missing_clipboard(self) -> None:
        popup = AuthDevicePopupScreen("Title", "msg", Event())
        feedback = _StubStatic()
        popup.app = object()

        def _query_one(selector: str, _widget_type: object) -> _StubStatic:
            assert selector == "#auth-device-popup-feedback"
            return feedback

        popup.query_one = _query_one  # type: ignore[method-assign]

        popup._copy_text("copy-me", "copied")

        assert feedback.text == "clipboard unavailable in this runtime"
