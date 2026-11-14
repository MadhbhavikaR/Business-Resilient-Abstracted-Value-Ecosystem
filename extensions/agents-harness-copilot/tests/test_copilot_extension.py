"""Copilot add-on wiring: service, check command, and CLI contract."""

import sys
from pathlib import Path

import pytest
from agents_harness_copilot.agents_harness_copilot_extension import CopilotHarnessExtension
from brave_agents_sdk.harness_service import HarnessService

_COPILOT_FAKE = """\
import json, sys
print(json.dumps({"type": "assistant.message",
                  "data": {"content": "{\\"title\\": \\"T\\"}"}}), flush=True)
"""


def _initialized() -> CopilotHarnessExtension:
    extension = CopilotHarnessExtension()
    extension.on_initialize(None)
    return extension


def test_identity_matches_the_folder_name() -> None:
    extension = CopilotHarnessExtension()

    assert extension.name == "agents-harness-copilot"
    assert extension.capabilities == frozenset({"agents.invoke.copilot"})


def test_provide_services_exports_the_harness_service() -> None:
    services = _initialized().provide_services(object())

    assert set(services) == {"agents.invoke.copilot"}
    assert isinstance(services["agents.invoke.copilot"], HarnessService)


def test_cli_exposes_only_the_check_command() -> None:
    commands = _initialized().cli_commands()

    assert [command.name for command in commands] == ["copilot:check"]


def test_provide_services_before_initialize_fails_with_fix_line() -> None:
    with pytest.raises(RuntimeError, match="fix: call on_initialize before provide_services"):
        CopilotHarnessExtension().provide_services(object())


def test_service_runs_a_prompt_through_a_fake_executable(tmp_path: Path) -> None:
    exe = tmp_path / "copilot"
    exe.write_text(f"#!{sys.executable}\n" + _COPILOT_FAKE, encoding="utf-8")
    exe.chmod(0o755)
    extension = CopilotHarnessExtension()
    extension.executable = str(exe)
    extension.on_initialize(None)

    service = extension.provide_services(object())["agents.invoke.copilot"]
    result = service.invoke(prompt="Say T", timeout_seconds=10.0)

    assert result["status"] == "completed"
    assert result["text"] == '{"title": "T"}'
