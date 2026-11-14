"""Tests for the TUI renderer of ``interaction.request``. The runtime is faked."""

from __future__ import annotations

import pytest

from brave_core_sdk.interaction.interaction_request import InteractionRequest
from brave_tui.tui_interaction.brave_tui_tui_interaction_renderer import TuiInteractionRenderer
from doubles.extensions.brave_tui.answering_runtime import _AnsweringRuntime
from doubles.extensions.brave_tui.silent_runtime import _SilentRuntime


def _request(kind: str, **extra: object) -> InteractionRequest:
    return InteractionRequest.from_payload({"kind": kind, "prompt": "Pick", **extra})


def test_text_answer_is_returned() -> None:
    runtime = _AnsweringRuntime({"answer": "hello"})

    response = TuiInteractionRenderer(runtime).render(_request("text"))

    assert response.value == "hello"
    assert response.cancelled is False
    assert runtime.schemas[0]["fields"][0]["kind"] == "text"


def test_secret_uses_password_field() -> None:
    runtime = _AnsweringRuntime({"answer": "s3cret"})

    response = TuiInteractionRenderer(runtime).render(_request("secret"))

    assert response.value == "s3cret"
    assert runtime.schemas[0]["fields"][0]["kind"] == "password"


def test_confirm_uses_checkbox_and_keeps_bool() -> None:
    runtime = _AnsweringRuntime({"answer": True})

    response = TuiInteractionRenderer(runtime).render(_request("confirm"))

    assert response.value is True
    assert runtime.schemas[0]["fields"][0]["kind"] == "checkbox"


def test_choice_uses_dropdown_with_options() -> None:
    runtime = _AnsweringRuntime({"answer": "beta"})

    response = TuiInteractionRenderer(runtime).render(
        _request("single_choice", choices=["alpha", "beta"], default="alpha")
    )

    field = runtime.schemas[0]["fields"][0]
    assert field["kind"] == "dropdown"
    assert field["options"] == ["alpha", "beta"]
    assert field["value"] == "alpha"
    assert response.value == "beta"


def test_dismissed_popup_is_cancelled() -> None:
    response = TuiInteractionRenderer(_AnsweringRuntime(None)).render(_request("text"))

    assert response.cancelled is True
    assert response.value is None


def test_missing_answer_before_timeout_fails_with_fix() -> None:
    renderer = TuiInteractionRenderer(_SilentRuntime(), timeout_seconds=0.01)

    with pytest.raises(RuntimeError, match="fix:"):
        renderer.render(_request("text"))
