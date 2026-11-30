"""Tests for the slash-command registrar and its argument parsing."""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import pytest

from brave_workflows.services.brave_workflows_slash_command_arguments import WorkflowsSlashCommandArguments
from brave_workflows.services.brave_workflows_slash_command_registrar import WorkflowsSlashCommandRegistrar


class _FakeCommands:
    def __init__(self) -> None:
        self.registered: dict[str, Any] = {}

    def register(self, name: str, *, description: str, handler: Any) -> None:
        self.registered[name] = handler


class _FakeSdk:
    def __init__(self) -> None:
        self.commands = _FakeCommands()


class _FakeServices(dict):
    pass


@dataclass
class _FakeService:
    result: Any = None
    error: Exception | None = None
    calls: list[tuple[str, dict[str, Any]]] | None = None

    def __post_init__(self) -> None:
        self.calls = []

    def run(self, workflow_id: str, inputs: dict[str, Any]) -> Any:
        self.calls.append((workflow_id, inputs))
        if self.error is not None:
            raise self.error
        return self.result

    def run_directory(self, run_id: str) -> str:
        return f"/runs/{run_id}"


def test_arguments_keep_json_types_and_plain_strings() -> None:
    inputs = WorkflowsSlashCommandArguments.parse(["name=dataforge", "count=2", 'flags={"a":1}'])

    assert inputs == {"name": "dataforge", "count": 2, "flags": {"a": 1}}


def test_arguments_reject_token_without_key_value() -> None:
    with pytest.raises(ValueError, match="must use key=value"):
        WorkflowsSlashCommandArguments.parse(["dataforge"])


def test_registrar_is_absent_without_tui_sdk() -> None:
    assert WorkflowsSlashCommandRegistrar.from_services(_FakeServices(), _FakeService()) is None


def test_registrar_registers_one_command_per_qualified_id() -> None:
    sdk = _FakeSdk()
    services = _FakeServices({"tui.sdk": sdk})
    registrar = WorkflowsSlashCommandRegistrar.from_services(services, _FakeService())

    assert registrar is not None
    registrar.register(("dataforge:get_running",))

    assert set(sdk.commands.registered) == {"/dataforge:get_running"}


def test_handler_runs_workflow_with_parsed_inputs() -> None:
    sdk = _FakeSdk()
    service = _FakeService(
        result=SimpleNamespace(run_id="r1", status=SimpleNamespace(value="completed"), error_message=None)
    )
    registrar = WorkflowsSlashCommandRegistrar.from_services(_FakeServices({"tui.sdk": sdk}), service)
    assert registrar is not None
    registrar.register(("dataforge:get_running",))

    output = sdk.commands.registered["/dataforge:get_running"](object(), ["track=full"])

    assert service.calls == [("dataforge:get_running", {"track": "full"})]
    assert output.splitlines()[0] == "run r1: completed"


def test_handler_reports_invalid_input_message() -> None:
    sdk = _FakeSdk()
    service = _FakeService(error=ValueError("input 'track' is not allowed"))
    registrar = WorkflowsSlashCommandRegistrar.from_services(_FakeServices({"tui.sdk": sdk}), service)
    assert registrar is not None
    registrar.register(("dataforge:get_running",))

    output = sdk.commands.registered["/dataforge:get_running"](object(), ["track=bogus"])

    assert output == "dataforge:get_running: input 'track' is not allowed"
