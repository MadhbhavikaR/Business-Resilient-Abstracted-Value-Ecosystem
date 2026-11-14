"""Copilot CLI adapter, driven by a fake executable that speaks its JSON protocol."""

import sys
from pathlib import Path

from agents_harness_copilot.agents_harness_copilot_copilot_cli_adapter import CopilotCliAdapter
from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.never_cancel_signal import NeverCancelSignal

_COPILOT_FAKE = """\
import json, sys
if {MODE} == "exit":
    sys.exit(3)
if {MODE} == "hang":
    import time
    time.sleep(60)
for delta in ("{\\"title\\":", " \\"T\\"}"):
    print(json.dumps({"type": "assistant.message_delta",
                      "data": {"deltaContent": delta}}), flush=True)
print(json.dumps({"type": "assistant.message",
                  "data": {"content": "{\\"title\\": \\"T\\"}"}}), flush=True)
"""


def _write_fake(tmp_path: Path, mode: str) -> str:
    path = tmp_path / "copilot"
    path.write_text(f"#!{sys.executable}\n" + _COPILOT_FAKE.replace("{MODE}", repr(mode)), encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def _request(timeout: float = 10.0) -> HarnessRequest:
    return HarnessRequest(prompt="Say T", timeout_seconds=timeout)


def _collect(adapter: CopilotCliAdapter, request: HarnessRequest):
    events = []
    outcome = adapter.invoke(request, NeverCancelSignal(), events.append)
    return outcome, events


def test_returns_final_assistant_message(tmp_path: Path) -> None:
    exe = _write_fake(tmp_path, "ok")
    outcome, events = _collect(CopilotCliAdapter(CommandResolver(), executable=exe), _request())

    assert outcome.status is HarnessStatus.COMPLETED
    assert outcome.text == '{"title": "T"}'
    assert any(event.kind.value == "text_delta" for event in events)


def test_nonzero_exit_fails(tmp_path: Path) -> None:
    exe = _write_fake(tmp_path, "exit")
    outcome, _ = _collect(CopilotCliAdapter(CommandResolver(), executable=exe), _request())

    assert outcome.status is HarnessStatus.FAILED


def test_timeout_reports_timed_out(tmp_path: Path) -> None:
    exe = _write_fake(tmp_path, "hang")
    outcome, _ = _collect(CopilotCliAdapter(CommandResolver(), executable=exe), _request(timeout=0.5))

    assert outcome.status is HarnessStatus.TIMED_OUT


def test_capabilities_are_declared() -> None:
    caps = CopilotCliAdapter(CommandResolver()).capabilities

    assert caps.streaming is True
    assert caps.cancel is False
