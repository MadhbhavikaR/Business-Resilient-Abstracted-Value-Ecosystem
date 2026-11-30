"""Tests for harness questions sent through a subprocess adapter and the service facade."""

from __future__ import annotations

import pytest
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_service import HarnessService
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.never_cancel_signal import NeverCancelSignal
from doubles.brave_agents_sdk.passthrough_resolver import PassthroughResolver
from doubles.brave_agents_sdk.question_script_adapter import QuestionScriptAdapter


def test_question_is_answered_through_service_callback() -> None:
    service = HarnessService(QuestionScriptAdapter(PassthroughResolver()))
    questions: list[dict] = []
    events: list[dict] = []

    def answer(question: dict) -> str:
        questions.append(question)
        return "yes"

    result = service.invoke(
        prompt="p",
        timeout_seconds=10,
        on_event=events.append,
        on_question=answer,
    )

    assert result == {"status": "completed", "text": "answer=yes", "error_message": ""}
    assert questions == [{"kind": "question", "text": "Proceed?", "choices": []}]
    assert events == [{"kind": "question", "text": "Proceed?"}]


def test_question_without_callback_fails_with_fix() -> None:
    adapter = QuestionScriptAdapter(PassthroughResolver())

    outcome = adapter.invoke(_request(), NeverCancelSignal(), lambda _event: None, None)

    assert outcome.status is HarnessStatus.FAILED
    assert "no on_question callback" in outcome.error_message
    assert "fix: pass on_question to invoke." in outcome.error_message


def test_question_fails_when_adapter_cannot_send_answers() -> None:
    adapter = QuestionScriptAdapter(PassthroughResolver())
    adapter.answer_message = lambda record, answer: None

    outcome = adapter.invoke(_request(), NeverCancelSignal(), lambda _event: None, lambda _event: "yes")

    assert outcome.status is HarnessStatus.FAILED
    assert "cannot send answers" in outcome.error_message
    assert "fix: override answer_message" in outcome.error_message


def test_service_rejects_non_text_answer() -> None:
    service = HarnessService(QuestionScriptAdapter(PassthroughResolver()))

    with pytest.raises(TypeError, match="fix: return the answer text"):
        service.invoke(prompt="p", timeout_seconds=10, on_question=lambda _question: 42)


def _request() -> HarnessRequest:
    return HarnessRequest(prompt="p", timeout_seconds=10)
