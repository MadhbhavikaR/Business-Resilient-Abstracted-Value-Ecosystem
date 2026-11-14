"""Contract tests built from pi RPC traces recorded from the live binary (pi 1.4.0)."""

import json
from pathlib import Path

from agents_harness_pi.agents_harness_pi_pi_rpc_adapter import PiRpcAdapter
from brave_agents_sdk.command_resolver import CommandResolver

_FIXTURES = Path(__file__).parent / "fixtures"


def _records(name: str) -> list[dict]:
    lines = (_FIXTURES / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _adapter() -> PiRpcAdapter:
    return PiRpcAdapter(CommandResolver())


def test_get_state_trace_is_a_successful_response_to_its_request() -> None:
    (record,) = _records("rpc_get_state_response.jsonl")

    assert record["type"] == "response"
    assert record["command"] == "get_state"
    assert record["success"] is True
    assert record["id"] == "probe-1"


def test_get_state_trace_reports_session_and_model_fields() -> None:
    (record,) = _records("rpc_get_state_response.jsonl")
    data = record["data"]

    assert isinstance(data["sessionId"], str) and data["sessionId"]
    assert data["isStreaming"] is False
    assert data["model"]["provider"]
    assert data["messageCount"] == 0


def test_unknown_command_trace_is_a_failed_response_with_error_text() -> None:
    (record,) = _records("rpc_unknown_command_response.jsonl")

    assert record["type"] == "response"
    assert record["success"] is False
    assert record["error"].startswith("Unknown command")


def test_adapter_ignores_response_records_that_are_not_prompts() -> None:
    adapter = _adapter()
    for record in _records("rpc_get_state_response.jsonl") + _records("rpc_unknown_command_response.jsonl"):
        assert adapter.map_record(record) is None
        assert adapter.terminal_outcome(record, text="") is None
