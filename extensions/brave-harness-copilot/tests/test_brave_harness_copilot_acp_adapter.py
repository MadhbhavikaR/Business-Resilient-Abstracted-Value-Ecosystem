"""Copilot ACP adapter, driven by a fake ``copilot --acp`` server."""

import json
import threading
import time
from pathlib import Path

import pytest
from brave_harness_copilot import brave_harness_copilot_acp_adapter as acp_adapter
from brave_harness_copilot.brave_harness_copilot_acp_adapter import CopilotAcpAdapter
from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_approval_store import HarnessApprovalStore
from brave_agents_sdk.harness_error import HarnessError
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_mcp_server import HarnessMcpServer
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.never_cancel_signal import NeverCancelSignal

_AGENT_MODE = "https://agentclientprotocol.com/protocol/session-modes#agent"
_PLAN_MODE = "https://agentclientprotocol.com/protocol/session-modes#plan"


class _Flag:
    def __init__(self) -> None:
        self._set = threading.Event()

    @property
    def is_cancelled(self) -> bool:
        return self._set.is_set()

    def cancel(self) -> None:
        self._set.set()


def _run(
    adapter: CopilotAcpAdapter,
    prompt: str = "Say T",
    *,
    timeout: float = 10.0,
    model: str | None = None,
    cwd: Path | None = None,
    options: dict | None = None,
    on_question=None,
    cancel=None,
) -> tuple[HarnessOutcome, list[HarnessEvent]]:
    events: list[HarnessEvent] = []
    request = HarnessRequest(
        prompt=prompt, timeout_seconds=timeout, model=model, working_directory=cwd, options=options
    )
    outcome = adapter.invoke(request, cancel or NeverCancelSignal(), events.append, on_question)
    return outcome, events


def _requests(tmp_path: Path) -> list[str]:
    log = tmp_path / "requests.log"
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def _prompts(tmp_path: Path) -> list[str]:
    """Return the prompt texts the fake server received. Each one ends with the user text."""
    return [json.loads(line[len("prompt ") :]) for line in _requests(tmp_path) if line.startswith("prompt ")]


def test_prompt_streams_thinking_and_the_answer(fake_copilot) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    outcome, events = _run(adapter)

    assert outcome.status is HarnessStatus.COMPLETED
    assert outcome.text == "T"
    assert [(event.kind, event.text) for event in events] == [
        (HarnessEventKind.THINKING, "thinking"),
        (HarnessEventKind.TEXT_DELTA, "T"),
    ]


def test_session_is_reused_across_prompts(fake_copilot, tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    _run(adapter, "first")
    outcome, _ = _run(adapter, "second")

    assert outcome.status is HarnessStatus.COMPLETED
    assert [line for line in _requests(tmp_path) if line.startswith("session/new")] == [
        f"session/new {Path.cwd()}"
    ]
    assert _prompts(tmp_path)[0].endswith("first")
    assert _prompts(tmp_path)[-1].endswith("second")


def test_new_working_directory_starts_a_new_session(fake_copilot, tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    _run(adapter, cwd=tmp_path)
    _run(adapter, cwd=tmp_path / "other")

    assert len([line for line in _requests(tmp_path) if line.startswith("session/new")]) == 2


def _mcp_request(servers: tuple[HarnessMcpServer, ...]) -> HarnessRequest:
    return HarnessRequest(prompt="Say T", timeout_seconds=10, mcp_servers=servers)


def _sent_mcp_servers(tmp_path: Path) -> list[list[dict]]:
    lines = [line for line in _requests(tmp_path) if line.startswith("mcp_servers ")]
    return [json.loads(line[len("mcp_servers ") :]) for line in lines]


def test_mcp_servers_are_sent_in_session_new_in_acp_shape(fake_copilot, tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    server = HarnessMcpServer(name="sar", command="sar-mcp", args=("--stdio",), env={"SAR_BASE64": "abc"})

    adapter.invoke(_mcp_request((server,)), NeverCancelSignal(), lambda event: None)

    assert _sent_mcp_servers(tmp_path) == [
        [
            {
                "name": "sar",
                "command": "sar-mcp",
                "args": ["--stdio"],
                "env": [{"name": "SAR_BASE64", "value": "abc"}],
            }
        ]
    ]


def test_changed_mcp_servers_start_a_new_session(fake_copilot, tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    first = HarnessMcpServer(name="one", command="c1")
    second = HarnessMcpServer(name="two", command="c2")

    adapter.invoke(_mcp_request((first,)), NeverCancelSignal(), lambda event: None)
    adapter.invoke(_mcp_request((first,)), NeverCancelSignal(), lambda event: None)
    adapter.invoke(_mcp_request((second,)), NeverCancelSignal(), lambda event: None)

    assert [servers[0]["name"] for servers in _sent_mcp_servers(tmp_path)] == ["one", "two"]
    assert len([line for line in _requests(tmp_path) if line.startswith("session/new")]) == 2

    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("permission"))
    asked: list[HarnessEvent] = []

    def answer(event: HarnessEvent) -> str:
        asked.append(event)
        return "approve"

    outcome, _ = _run(adapter, on_question=answer)

    assert outcome.text == "option allow_once"
    assert [event.kind for event in asked] == [HarnessEventKind.PERMISSION]
    assert "Command: ls -la" in asked[0].text


def test_permission_denied_by_the_answer_rejects_the_tool(fake_copilot) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("permission"))

    outcome, _ = _run(adapter, on_question=lambda _event: "deny")

    assert outcome.text == "option reject_once"


def test_permission_without_an_answer_channel_is_rejected(fake_copilot) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("permission"))

    outcome, _ = _run(adapter)

    assert outcome.text == "option reject_once"


def test_allow_all_tools_approves_without_asking(fake_copilot) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("permission"))

    def unexpected(_event: HarnessEvent) -> str:
        raise AssertionError("the answer must not be asked when allow_all_tools is set")

    outcome, _ = _run(adapter, options={"allow_all_tools": True}, on_question=unexpected)

    assert outcome.text == "option allow_once"


def test_saved_always_approval_allows_without_a_popup(fake_copilot) -> None:
    HarnessApprovalStore().add("copilot", "Run ls")
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("permission"))

    def unexpected(_event: HarnessEvent) -> str:
        raise AssertionError("a saved approval must not show a permission popup")

    outcome, _ = _run(adapter, on_question=unexpected)

    assert outcome.text == "option allow_once"


def test_approve_always_saves_the_approval_and_allows_the_call(fake_copilot) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("permission"))
    asked: list[HarnessEvent] = []

    def answer(event: HarnessEvent) -> str:
        asked.append(event)
        return "approve_always"

    outcome, _ = _run(adapter, on_question=answer)

    assert outcome.text == "option allow_always"
    assert HarnessApprovalStore().is_approved("copilot", "Run ls")
    assert acp_adapter.PERMISSION_APPROVE_ALWAYS in asked[0].choices


def test_model_is_applied_and_unknown_model_fails_before_the_prompt(fake_copilot, tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    assert [card["id"] for card in adapter.list_models()] == ["auto", "claude-sonnet-5.5", "claude-haiku-5.5"]

    outcome, _ = _run(adapter, model="claude-haiku-5.5")
    bad, _ = _run(adapter, "never sent", model="no-such-model")

    assert outcome.status is HarnessStatus.COMPLETED
    assert "set_model claude-haiku-5.5" in _requests(tmp_path)
    assert bad.status is HarnessStatus.FAILED
    assert "unknown copilot model no-such-model" in bad.error_message
    assert not any(prompt.endswith("never sent") for prompt in _prompts(tmp_path))


def test_unknown_effort_fails_before_any_config_request(fake_copilot, tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    adapter.list_models()

    with pytest.raises(HarnessError, match="unknown copilot reasoning effort no-such-level"):
        adapter.set_effort("no-such-level")

    assert not any("set_config_option" in line for line in _requests(tmp_path))


def test_stored_model_and_effort_apply_to_a_new_session(fake_copilot, tmp_path: Path) -> None:
    first = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    first.set_model("claude-haiku-5.5")
    first.list_models()
    first.set_effort("high")
    sent_before = len(_requests(tmp_path))

    second = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    _run(second, "hello")

    sent = _requests(tmp_path)[sent_before:]
    assert "set_model claude-haiku-5.5" in sent
    assert "set_config_option high" in sent


def test_fresh_model_cache_is_served_without_starting_copilot(fake_copilot, tmp_path: Path) -> None:
    first = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    cards = first.list_models()
    sent_before = len(_requests(tmp_path))

    second = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    assert second.list_models() == cards
    assert len(_requests(tmp_path)) == sent_before


def test_stored_effort_that_the_cached_levels_do_not_offer_is_hidden(
    fake_copilot, brave_home: Path, caplog
) -> None:
    brave_home.mkdir(parents=True)
    now = time.time()
    (brave_home / "copilot-preferences.json").write_text(
        '{"model": "claude-haiku-5.5", "effort": "max"}', encoding="utf-8"
    )
    (brave_home / "copilot-model-cache.json").write_text(
        json.dumps(
            {
                "models": {"fetched_at": now, "cards": [{"id": "claude-haiku-5.5", "name": "Haiku"}]},
                "efforts": {"claude-haiku-5.5": {"fetched_at": now, "levels": ["low", "high"]}},
            }
        ),
        encoding="utf-8",
    )
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    assert adapter.current_selection() == {"model": "claude-haiku-5.5", "effort": ""}
    assert "copilot reasoning effort max from the preferences is not offered" in caplog.text


def test_stored_model_that_copilot_does_not_offer_is_ignored_with_a_warning(
    fake_copilot, tmp_path: Path, brave_home: Path, caplog
) -> None:
    brave_home.mkdir(parents=True)
    (brave_home / "copilot-preferences.json").write_text('{"model": "no-such-model"}', encoding="utf-8")
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    adapter.list_models()

    assert not any(line.startswith("set_model") for line in _requests(tmp_path))
    assert "copilot model no-such-model from the preferences is not offered" in caplog.text


def test_stored_selection_is_read_without_starting_copilot(
    fake_copilot, tmp_path: Path, brave_home: Path
) -> None:
    brave_home.mkdir(parents=True)
    (brave_home / "copilot-preferences.json").write_text(
        '{"model": "claude-haiku-5.5", "effort": "high"}', encoding="utf-8"
    )
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    assert adapter.current_selection() == {"model": "claude-haiku-5.5", "effort": "high"}
    assert _requests(tmp_path) == []

    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("hang"))
    cancel = _Flag()
    threading.Timer(0.5, cancel.cancel).start()

    outcome, _ = _run(adapter, cancel=cancel, timeout=30.0)

    assert outcome.status is HarnessStatus.CANCELLED


def test_mode_is_applied_and_unknown_mode_fails_before_any_request(fake_copilot, tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    assert [card["name"] for card in adapter.list_modes()] == ["Agent", "Plan", "Autopilot"]
    assert adapter.current_mode() == _AGENT_MODE

    adapter.set_mode(_PLAN_MODE)
    with pytest.raises(HarnessError, match="unknown copilot mode no-such-mode"):
        adapter.set_mode("no-such-mode")

    assert adapter.current_mode() == _PLAN_MODE
    assert [line for line in _requests(tmp_path) if line.startswith("set_mode")] == ["set_mode plan"]


def test_chosen_mode_is_applied_to_a_new_session_of_the_same_adapter(fake_copilot, tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))
    adapter.set_mode(_PLAN_MODE)

    _run(adapter, cwd=tmp_path / "other")

    assert [line for line in _requests(tmp_path) if line.startswith("set_mode")] == [
        "set_mode plan",
        "set_mode plan",
    ]


def test_chosen_mode_is_not_carried_into_a_new_adapter(fake_copilot, tmp_path: Path) -> None:
    CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok")).set_mode(_PLAN_MODE)

    fresh = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    assert fresh.current_mode() == _AGENT_MODE
    assert [line for line in _requests(tmp_path) if line.startswith("set_mode")] == ["set_mode plan"]


def test_timeout_stops_a_running_prompt(fake_copilot, monkeypatch) -> None:
    monkeypatch.setattr(acp_adapter, "POLL_SECONDS", 0.05)
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("hang"))

    outcome, _ = _run(adapter, timeout=0.5)

    assert outcome.status is HarnessStatus.TIMED_OUT


def test_stop_returns_at_once_and_keeps_the_process(fake_copilot, monkeypatch) -> None:
    monkeypatch.setattr(acp_adapter, "POLL_SECONDS", 0.05)
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ignore_cancel"))

    started = time.monotonic()
    outcome, _ = _run(adapter, "Say T HANG", timeout=0.3)

    assert outcome.status is HarnessStatus.TIMED_OUT
    assert time.monotonic() - started < 5
    assert adapter._client is not None


def test_stuck_stop_ends_the_process_and_the_next_prompt_carries_a_handoff(
    fake_copilot, monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(acp_adapter, "POLL_SECONDS", 0.05)
    monkeypatch.setattr(acp_adapter, "STOP_WAIT_SECONDS", 0.5)
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path / "home"))
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ignore_cancel"))
    _run(adapter, "Say T HANG", timeout=0.3)

    outcome, _ = _run(adapter, "Plan the release")

    assert outcome.status is HarnessStatus.COMPLETED
    handoffs = list((tmp_path / "home" / "handoffs").glob("copilot-*.md"))
    assert len(handoffs) == 1
    assert "Say T HANG" in handoffs[0].read_text(encoding="utf-8")
    assert "# Handoff from an ended Copilot session" in _prompts(tmp_path)[-1]
    assert sum(request.startswith("session/new") for request in _requests(tmp_path)) == 2


def test_next_prompt_after_a_stop_reuses_the_session_once_the_stopped_prompt_ends(
    fake_copilot, monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(acp_adapter, "POLL_SECONDS", 0.05)
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("hang"))
    _run(adapter, "Say T", timeout=0.3)

    outcome, _ = _run(adapter, "Plan the release", timeout=0.3)

    assert outcome.status is HarnessStatus.TIMED_OUT
    assert "did not end the stopped prompt" not in outcome.error_message
    assert sum(request.startswith("session/new") for request in _requests(tmp_path)) == 1


def test_late_events_after_a_stop_are_dropped(monkeypatch) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable="unused")
    received: list[HarnessEvent] = []
    run = acp_adapter._ActiveRun(received.append, None, False, "Say T")
    run.stopped = True
    adapter._run = run
    adapter._session_id = "session-1"

    adapter._on_notification(
        "session/update",
        {
            "sessionId": "session-1",
            "update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "late"}},
        },
    )

    assert received == []


def test_permission_after_a_stop_is_rejected() -> None:
    run = acp_adapter._ActiveRun(lambda _event: None, lambda _event: "a", True, "Say T")
    run.stopped = True
    options = [
        {"optionId": "allow", "kind": "allow_once"},
        {"optionId": "reject", "kind": "reject_once"},
    ]

    assert acp_adapter._decide_permission(run, {"toolCall": {}}, options, HarnessApprovalStore()) == "reject"


def test_question_is_answered_through_the_channel_and_the_answer_is_sent_back(
    fake_copilot, tmp_path: Path
) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("question"))
    asked: list[HarnessEvent] = []

    def answer(event: HarnessEvent) -> str:
        asked.append(event)
        return "b"

    outcome, _ = _run(adapter, on_question=answer)

    assert outcome.status is HarnessStatus.COMPLETED
    assert outcome.text == "final"
    assert [event.kind for event in asked] == [HarnessEventKind.QUESTION]
    assert "Pick one" in asked[0].text
    assert _prompts(tmp_path)[-1].endswith("Answer to question q1: b")


def test_malformed_question_block_fails_the_prompt(fake_copilot) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("bad_question"))

    outcome, _ = _run(adapter, on_question=lambda _event: "a")

    assert outcome.status is HarnessStatus.FAILED


def test_question_without_an_answer_channel_fails_the_prompt(fake_copilot) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("question"))

    outcome, _ = _run(adapter)

    assert outcome.status is HarnessStatus.FAILED
    assert "no answer channel" in outcome.error_message


def test_missing_executable_fails_with_a_fix_line(tmp_path: Path) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=str(tmp_path / "missing-copilot"))

    outcome, _ = _run(adapter)

    assert outcome.status is HarnessStatus.FAILED
    assert "harness executable not found" in outcome.error_message



def test_close_stops_the_persistent_acp_process(fake_copilot) -> None:
    adapter = CopilotAcpAdapter(CommandResolver(), executable=fake_copilot("ok"))

    outcome, _ = _run(adapter)

    assert outcome.status is HarnessStatus.COMPLETED
    client = adapter._client
    assert client is not None and client.alive

    adapter.close()

    assert not client.alive
    assert adapter._client is None
    assert adapter._session_id is None
