"""Tests for auth mode popup base screen module."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from threading import Event
from types import ModuleType
from typing import Generic, TypeVar


_T = TypeVar("_T")


class _StubKey:
    def __init__(self, key: str) -> None:
        self.key = key
        self.stopped = False

    def stop(self) -> None:
        self.stopped = True


class _StubStatic:
    def __init__(self) -> None:
        self.text = ""

    def update(self, text: str) -> None:
        self.text = text


class _StubModalScreen(Generic[_T]):
    def __init__(self, *, id: str) -> None:
        self.id = id

    def dismiss(self, _result: object = None) -> None:
        return None


def _load_popup_base_class() -> type:
    previous = sys.modules.get("auth_popup_screens")

    stub = ModuleType("auth_popup_screens")
    stub.Key = _StubKey
    stub.ModalScreen = _StubModalScreen
    stub.Static = _StubStatic
    sys.modules["auth_popup_screens"] = stub

    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "auth"
        / "src"
        / "auth_mode_popup_screen.py"
    )
    spec = importlib.util.spec_from_file_location("_auth_mode_popup_screen_test", module_path)
    if spec is None or spec.loader is None:
        raise AssertionError("Failed to load auth_mode_popup_screen module spec")

    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    finally:
        if previous is None:
            sys.modules.pop("auth_popup_screens", None)
        else:
            sys.modules["auth_popup_screens"] = previous

    return module._AuthModePopupScreen


_AuthModePopupScreen = _load_popup_base_class()


class _PopupUnderTest(_AuthModePopupScreen):
    def __init__(self, submit_result: bool = True) -> None:
        self._submit_result = submit_result
        self.dismiss_calls: list[object] = []
        super().__init__(
            screen_id="auth-screen",
            auth_type="device_code",
            provider=" provider-a ",
            message=" message ",
            result_holder={},
            done_event=Event(),
        )

    def dismiss(self, result: object = None) -> None:  # type: ignore[override]
        self.dismiss_calls.append(result)

    def _submit_form(self) -> bool:
        return self._submit_result


class TestAuthModePopupScreen:
    """Verify shared auth popup base behavior."""

    def test_escape_key_cancels_flow_and_stops_event(self) -> None:
        popup = _PopupUnderTest(submit_result=False)
        popup._result_holder["token"] = "value"  # noqa: SLF001
        key_event = _StubKey("Escape")

        popup.on_key(key_event)

        assert popup._result_holder == {"cancelled": "true"}  # noqa: SLF001
        assert popup._done_event.is_set() is True  # noqa: SLF001
        assert popup.dismiss_calls == [None]
        assert key_event.stopped is True

    def test_enter_key_stops_only_when_submit_succeeds(self) -> None:
        success_popup = _PopupUnderTest(submit_result=True)
        success_event = _StubKey("enter")
        success_popup.on_key(success_event)

        fail_popup = _PopupUnderTest(submit_result=False)
        fail_event = _StubKey("enter")
        fail_popup.on_key(fail_event)

        assert success_event.stopped is True
        assert fail_event.stopped is False

    def test_complete_trims_payload_and_skips_blank_values(self) -> None:
        popup = _PopupUnderTest(submit_result=False)

        completed = popup._complete(api_key="  abc  ", empty="   ")  # noqa: SLF001

        assert completed is True
        assert popup._result_holder == {  # noqa: SLF001
            "auth_type": "device_code",
            "api_key": "abc",
        }
        assert popup._done_event.is_set() is True  # noqa: SLF001
        assert popup.dismiss_calls == [None]

    def test_feedback_updates_target_widget(self) -> None:
        popup = _PopupUnderTest(submit_result=False)
        fake_static = _StubStatic()

        def _query_one(selector: str, _widget_type: object) -> _StubStatic:
            assert selector == "#auth-mode-feedback"
            return fake_static

        popup.query_one = _query_one  # type: ignore[method-assign]

        popup._feedback("Needs input")  # noqa: SLF001

        assert fake_static.text == "Needs input"
