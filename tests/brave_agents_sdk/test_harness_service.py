"""Tests for the plain-dict harness service facade."""

from __future__ import annotations

from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_service import HarnessService
from brave_agents_sdk.harness_status import HarnessStatus
from doubles.brave_agents_sdk.recording_adapter import RecordingAdapter


def test_invoke_returns_plain_dict_with_status_text_and_error() -> None:
    adapter = RecordingAdapter(HarnessOutcome(status=HarnessStatus.COMPLETED, text="done"))
    service = HarnessService(adapter)

    result = service.invoke(prompt="hi", timeout_seconds=5)

    assert result == {"status": "completed", "text": "done", "error_message": ""}
    assert service.name == "fake"


def test_invoke_maps_request_fields() -> None:
    adapter = RecordingAdapter(HarnessOutcome(status=HarnessStatus.COMPLETED))
    service = HarnessService(adapter)

    service.invoke(
        prompt="p",
        timeout_seconds=7.5,
        model="m1",
        working_directory="/tmp/work",
        options={"k": "v"},
    )

    request = adapter.last_request
    assert request is not None
    assert request.prompt == "p"
    assert request.timeout_seconds == 7.5
    assert request.model == "m1"
    assert str(request.working_directory) == "/tmp/work"
    assert request.options == {"k": "v"}


def test_on_event_receives_kind_and_text_dicts() -> None:
    event = HarnessEvent(kind=HarnessEventKind.TEXT_DELTA, text="abc")
    adapter = RecordingAdapter(HarnessOutcome(status=HarnessStatus.COMPLETED), (event,))
    seen: list[dict] = []

    HarnessService(adapter).invoke(prompt="p", timeout_seconds=1, on_event=seen.append)

    assert len(seen) == 1
    assert seen[0]["text"] == "abc"
    assert "kind" in seen[0]
