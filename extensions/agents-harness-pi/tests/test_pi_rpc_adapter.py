"""pi RPC adapter, driven by a fake executable that speaks the pi RPC protocol."""

import sys
from pathlib import Path

from agents_harness_pi.agents_harness_pi_pi_rpc_adapter import PiRpcAdapter
from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.never_cancel_signal import NeverCancelSignal

_PI_FAKE = """\
import json, sys
for line in sys.stdin:
    message = json.loads(line)
    if message.get("type") != "prompt":
        continue
    for delta in ("{\\"title\\":", " \\"T\\"}"):
        event = {"type": "message_update",
                 "assistantMessageEvent": {"type": "text_delta", "delta": delta}}
        print(json.dumps(event), flush=True)
    success = {MODE} != "fail"
    print(json.dumps({"type": "response", "command": "prompt", "success": success,
                      "id": message.get("id")}), flush=True)
    if success:
        print(json.dumps({"type": "agent_settled"}), flush=True)
    else:
        break
"""


def _write_fake(tmp_path: Path, mode: str) -> str:
    path = tmp_path / "pi"
    script = f"#!{sys.executable}\n" + _PI_FAKE.replace("{MODE}", repr(mode))
    path.write_text(script, encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def _request() -> HarnessRequest:
    return HarnessRequest(prompt="Say T", timeout_seconds=10.0)


def _collect(adapter: PiRpcAdapter, request: HarnessRequest):
    events = []
    outcome = adapter.invoke(request, NeverCancelSignal(), events.append)
    return outcome, events


def test_streams_deltas_and_completes(tmp_path: Path) -> None:
    exe = _write_fake(tmp_path, "ok")
    outcome, events = _collect(PiRpcAdapter(CommandResolver(), executable=exe), _request())

    assert outcome.status is HarnessStatus.COMPLETED
    assert outcome.text == '{"title": "T"}'
    assert [event.text for event in events if event.kind.value == "text_delta"] == [
        '{"title":',
        ' "T"}',
    ]


def test_failed_prompt_response_fails(tmp_path: Path) -> None:
    exe = _write_fake(tmp_path, "fail")
    outcome, _ = _collect(PiRpcAdapter(CommandResolver(), executable=exe), _request())

    assert outcome.status is HarnessStatus.FAILED


def test_capabilities_are_declared() -> None:
    caps = PiRpcAdapter(CommandResolver()).capabilities

    assert caps.streaming is True
