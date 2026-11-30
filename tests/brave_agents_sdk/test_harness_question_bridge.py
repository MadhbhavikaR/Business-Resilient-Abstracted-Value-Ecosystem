"""Tests for the TUI bridge that answers harness questions and permissions."""

from __future__ import annotations

from typing import Any

import pytest
from brave_agents_sdk.harness_question_bridge import APPROVE, CANCELLED_ANSWER, DENY, HarnessQuestionBridge


class _FakeFormRenderer:
    def __init__(self, result: dict[str, object] | None) -> None:
        self.result = result
        self.calls: list[dict[str, Any]] = []

    def render_form(
        self,
        title: str,
        message: str,
        fields: list[dict[str, object]],
        timeout_seconds: float | None = None,
    ) -> dict[str, object] | None:
        self.calls.append(
            {"title": title, "message": message, "fields": fields, "timeout_seconds": timeout_seconds}
        )
        return self.result


def _bridge(result: dict[str, object] | None) -> tuple[HarnessQuestionBridge, _FakeFormRenderer]:
    renderer = _FakeFormRenderer(result)
    bridge = HarnessQuestionBridge({"interaction.renderer.tui": renderer}, "copilot")
    return bridge, renderer


def test_permission_is_a_radio_with_deny_preselected_and_approve_returns_approve() -> None:
    bridge, renderer = _bridge({"decision": "approve"})

    answer = bridge.ask({"kind": "permission", "text": "Command: ls /tmp"})

    assert answer == APPROVE
    fields = renderer.calls[0]["fields"]
    assert [field["name"] for field in fields] == ["decision"]
    assert fields[0]["kind"] == "radio"
    assert fields[0]["value"] == DENY
    assert "Command: ls /tmp" in str(renderer.calls[0]["message"])


def test_cancelled_permission_is_denied() -> None:
    bridge, _ = _bridge(None)

    assert bridge.ask({"kind": "permission", "text": "Command: rm x"}) == DENY


def test_question_combines_picked_option_with_note() -> None:
    bridge, renderer = _bridge({"choice": "Staging", "note": "use the eu region"})

    answer = bridge.ask({"kind": "question", "text": "Which env?", "choices": ["Staging", "Prod"]})

    assert answer == "Staging\nuse the eu region"
    names = [field["name"] for field in renderer.calls[0]["fields"]]
    assert names == ["choice", "note"]


def test_question_without_choices_uses_the_note_only() -> None:
    bridge, renderer = _bridge({"note": "yes"})

    assert bridge.ask({"kind": "question", "text": "Proceed?"}) == "yes"
    assert [field["name"] for field in renderer.calls[0]["fields"]] == ["note"]


def test_cancelled_question_returns_no_answer_text() -> None:
    bridge, _ = _bridge(None)

    assert bridge.ask({"kind": "question", "text": "Proceed?"}) == CANCELLED_ANSWER


def test_empty_question_answer_returns_no_answer_text() -> None:
    bridge, _ = _bridge({"choice": "", "note": "  "})

    assert bridge.ask({"kind": "question", "text": "Proceed?", "choices": ["A"]}) == CANCELLED_ANSWER


def test_missing_renderer_raises_with_fix() -> None:
    bridge = HarnessQuestionBridge({}, "copilot")

    with pytest.raises(RuntimeError, match="fix: start the BRAVE TUI"):
        bridge.ask({"kind": "question", "text": "Proceed?"})


def test_popup_wait_seconds_is_passed_to_the_popup() -> None:
    renderer = _FakeFormRenderer({"decision": "approve"})
    bridge = HarnessQuestionBridge({"interaction.renderer.tui": renderer}, "copilot", popup_wait_seconds=45.0)

    bridge.ask({"kind": "permission", "text": "Command: ls"})

    assert renderer.calls[0]["timeout_seconds"] == 45.0
