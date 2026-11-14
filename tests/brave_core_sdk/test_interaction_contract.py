"""Tests for the harness-neutral interaction contract in brave_core_sdk."""

from __future__ import annotations

import pytest

from brave_core_sdk.interaction.interaction_answer_parser import InteractionAnswerParser
from brave_core_sdk.interaction.interaction_request import APPROVE_DENY_CHOICES, InteractionRequest
from brave_core_sdk.interaction.interaction_service import InteractionService
from brave_core_sdk.interaction.interaction_response import InteractionResponse
from brave_core_sdk.interaction.stdin_interaction_renderer import StdinInteractionRenderer
from doubles.brave_core_sdk.fake_renderer import FakeRenderer


def _request(kind: str, **extra: object) -> InteractionRequest:
    payload: dict[str, object] = {"kind": kind, "prompt": "Question?", **extra}
    return InteractionRequest.from_payload(payload)


def test_request_accepts_text_payload() -> None:
    request = _request("text", default="abc")

    assert request.prompt == "Question?"
    assert request.default == "abc"
    assert request.required is True


def test_request_rejects_unknown_kind_with_fix() -> None:
    with pytest.raises(ValueError, match="fix:"):
        _request("no-such-kind")


def test_request_rejects_empty_prompt() -> None:
    with pytest.raises(ValueError, match="prompt"):
        InteractionRequest.from_payload({"kind": "text", "prompt": "  "})


def test_choice_kind_requires_choices() -> None:
    with pytest.raises(ValueError, match="choices"):
        _request("single_choice")


def test_approve_deny_uses_fixed_choices() -> None:
    request = _request("approve_deny")

    assert request.choices == APPROVE_DENY_CHOICES


def test_default_must_be_in_choices() -> None:
    with pytest.raises(ValueError, match="default"):
        _request("single_choice", choices=["a", "b"], default="c")


def test_response_payload_shape() -> None:
    assert InteractionResponse(value="x", cancelled=False).to_payload() == {
        "value": "x",
        "cancelled": False,
    }


def test_parser_uses_default_for_empty_optional_answer() -> None:
    request = _request("text", required=False, default="fallback")

    assert InteractionAnswerParser().parse(request, "   ") == "fallback"


def test_parser_rejects_empty_required_answer() -> None:
    with pytest.raises(ValueError, match="fix:"):
        InteractionAnswerParser().parse(_request("text"), "")


@pytest.mark.parametrize(("raw", "expected"), [("y", True), ("YES", True), ("n", False)])
def test_parser_reads_confirm_answers(raw: str, expected: bool) -> None:
    assert InteractionAnswerParser().parse(_request("confirm"), raw) is expected


def test_parser_rejects_bad_confirm_answer() -> None:
    with pytest.raises(ValueError, match="fix:"):
        InteractionAnswerParser().parse(_request("confirm"), "maybe")


def test_parser_accepts_choice_by_number_and_name() -> None:
    request = _request("single_choice", choices=["alpha", "beta"])
    parser = InteractionAnswerParser()

    assert parser.parse(request, "2") == "beta"
    assert parser.parse(request, "alpha") == "alpha"


def test_parser_reads_multi_choice_list() -> None:
    request = _request("multi_choice", choices=["alpha", "beta", "gamma"])

    assert InteractionAnswerParser().parse(request, "1, gamma") == ["alpha", "gamma"]


def test_stdin_renderer_reads_one_line_and_writes_prompt() -> None:
    written: list[str] = []
    renderer = StdinInteractionRenderer(
        read=lambda _prompt: "beta",
        write=written.append,
    )

    response = renderer.render(_request("single_choice", choices=["alpha", "beta"]))

    assert response.value == "beta"
    assert response.cancelled is False
    assert any("Question?" in line for line in written)


def test_stdin_renderer_uses_hidden_reader_for_secret() -> None:
    renderer = StdinInteractionRenderer(
        read=lambda _prompt: "wrong",
        write=lambda _line: None,
        read_secret=lambda _prompt: "s3cret",
    )

    assert renderer.render(_request("secret")).value == "s3cret"


def test_stdin_renderer_reports_cancel_on_end_of_input() -> None:
    def _eof(_prompt: str) -> str:
        raise EOFError

    renderer = StdinInteractionRenderer(read=_eof, write=lambda _line: None)

    response = renderer.render(_request("text"))

    assert response.cancelled is True
    assert response.value is None


def test_service_validates_then_asks_resolved_renderer() -> None:
    renderer = FakeRenderer()
    service = InteractionService(lambda: renderer)

    result = service.invoke({"kind": "text", "prompt": "Name?"})

    assert result == {"value": "ok", "cancelled": False}
    assert renderer.seen[0].prompt == "Name?"


def test_service_rejects_invalid_payload_before_rendering() -> None:
    renderer = FakeRenderer()
    service = InteractionService(lambda: renderer)

    with pytest.raises(ValueError, match="kind"):
        service.invoke({"prompt": "Name?"})
    assert renderer.seen == []
