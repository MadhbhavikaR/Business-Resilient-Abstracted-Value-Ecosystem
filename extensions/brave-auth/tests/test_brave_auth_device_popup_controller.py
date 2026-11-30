"""Tests for the device-code popup controller that drives the workspace screen."""

from __future__ import annotations

from threading import Event
from unittest.mock import MagicMock

import pytest
from brave_tui_sdk.sdk_runtime import TuiSdkRuntime

from brave_auth_device_popup.brave_auth_device_popup_controller import AuthDevicePopupController
from brave_auth_device_popup.brave_auth_device_popup_model import (
    CANCELLED_TEXT,
    COPIED_CODE_TEXT,
    COPIED_MESSAGE_TEXT,
    COPY_EMPTY_TEXT,
    AuthDevicePopupModel,
)


def _controller(
    model: AuthDevicePopupModel | None = None,
) -> tuple[AuthDevicePopupController, MagicMock, Event]:
    runtime = MagicMock(spec=TuiSdkRuntime)
    cancel_event = Event()
    model = model or AuthDevicePopupModel(
        user_code="ABCD-1234",
        verification_url="https://example.com/device",
        message="Use device flow",
    )
    return AuthDevicePopupController(runtime, cancel_event, model), runtime, cancel_event


def _click(controller: AuthDevicePopupController, element_id: str) -> None:
    controller._on_event(element_id, {"event": "click"})


def test_open_passes_screen_paths_and_placeholders() -> None:
    controller, runtime, _ = _controller()

    controller.open()

    kwargs = runtime.open_workspace_screen.call_args.kwargs
    assert kwargs["screen_id"] == AuthDevicePopupController.SCREEN_ID
    assert kwargs["bsml_path"].endswith("auth_device_popup.bsml")
    assert kwargs["tcss_path"].endswith("auth_device_popup.tcss")
    assert kwargs["model"]["user_code"] == "ABCD-1234"
    assert kwargs["model"]["verification_url"] == "https://example.com/device"
    assert kwargs["key_bindings"]["escape"] == "cancel"


def test_copy_code_copies_value_and_shows_feedback() -> None:
    controller, runtime, cancel_event = _controller()
    controller.open()

    _click(controller, "copy-code")

    runtime.copy_text_to_clipboard.assert_called_once_with("ABCD-1234")
    assert runtime.update_workspace_screen.call_args.args[1]["feedback"] == COPIED_CODE_TEXT
    assert cancel_event.is_set() is False


def test_copy_url_and_message_copy_their_values() -> None:
    controller, runtime, _ = _controller()
    controller.open()

    _click(controller, "copy-url")
    _click(controller, "copy-message")

    assert runtime.copy_text_to_clipboard.call_args_list[0].args == ("https://example.com/device",)
    assert runtime.copy_text_to_clipboard.call_args_list[1].args == ("Use device flow",)
    feedback = runtime.update_workspace_screen.call_args.args[1]["feedback"]
    assert feedback == COPIED_MESSAGE_TEXT


def test_copy_with_empty_value_reports_nothing_to_copy() -> None:
    controller, runtime, _ = _controller(AuthDevicePopupModel(user_code="", verification_url="x"))
    controller.open()

    _click(controller, "copy-code")

    runtime.copy_text_to_clipboard.assert_not_called()
    assert runtime.update_workspace_screen.call_args.args[1]["feedback"] == COPY_EMPTY_TEXT


def test_cancel_sets_event_shows_feedback_and_closes_screen() -> None:
    controller, runtime, cancel_event = _controller()
    controller.open()

    _click(controller, "cancel")

    assert cancel_event.is_set() is True
    runtime.close_workspace_screen.assert_called_once_with(AuthDevicePopupController.SCREEN_ID)
    assert runtime.update_workspace_screen.call_args.args[1]["feedback"] == CANCELLED_TEXT


def test_closed_event_before_finish_requests_cancel() -> None:
    controller, _, cancel_event = _controller()
    controller.open()

    controller._on_event("", {"event": "closed"})

    assert cancel_event.is_set() is True


def test_closed_event_after_finish_does_not_request_cancel() -> None:
    controller, _, cancel_event = _controller()
    controller.open()
    controller.close()

    controller._on_event("", {"event": "closed"})

    assert cancel_event.is_set() is False


def test_validate_returns_payload_and_rejects_missing_values() -> None:
    payload = AuthDevicePopupModel.validate(
        {"user_code": " ABCD ", "verification_url": "https://x", "message": ""}
    )
    assert payload == {"user_code": "ABCD", "verification_url": "https://x"}

    with pytest.raises(ValueError, match="fix:"):
        AuthDevicePopupModel.validate({"user_code": "", "verification_url": "https://x"})
