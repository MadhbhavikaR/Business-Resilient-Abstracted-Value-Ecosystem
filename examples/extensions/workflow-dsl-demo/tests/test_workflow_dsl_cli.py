"""Tests for the workflow DSL demo headless CLI commands and input service."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from brave_core_sdk import CliCommand, ServerlessWorkflowCatalog
from doubles.extensions.fake_inputs import FakeInputs

if TYPE_CHECKING:
    from workflow_dsl_demo.workflow_dsl_demo_ext import WorkflowDslDemoExtension

_DEMO_ROOT = Path(__file__).resolve().parents[4] / "examples" / "extensions" / "workflow-dsl-demo"


@pytest.fixture
def commands(monkeypatch: pytest.MonkeyPatch) -> dict[str, CliCommand]:
    monkeypatch.syspath_prepend(str(_DEMO_ROOT / "src"))
    from workflow_dsl_demo.services.workflow_input_service import WorkflowInputService
    from workflow_dsl_demo.workflow_screen.workflow_cli import WorkflowCliCommands

    catalog = ServerlessWorkflowCatalog.load_from_directory(_DEMO_ROOT / "workflows")
    built = WorkflowCliCommands(WorkflowInputService(catalog)).commands()
    return {command.name: command for command in built}


def test_commands_are_named_and_described(commands: dict[str, CliCommand]) -> None:
    catalog = ServerlessWorkflowCatalog.load_from_directory(_DEMO_ROOT / "workflows")
    per_workflow = {
        f"workflow-dsl-demo:{workflow_id}:{suffix}"
        for workflow_id in catalog.ids()
        for suffix in ("inputs", "inputs:save")
    }
    assert (
        set(commands)
        == {
            "workflow-dsl-demo:workflows",
            "workflow-dsl-demo:inputs",
            "workflow-dsl-demo:inputs:save",
            "workflow-dsl-demo:inputs:clear",
            "workflow-dsl-demo:inputs:saved",
        }
        | per_workflow
    )
    for command in commands.values():
        assert command.summary.strip()


def test_per_workflow_inputs_are_flags_with_enum_choices(commands: dict[str, CliCommand]) -> None:
    command = commands["workflow-dsl-demo:sdk_onboarding:inputs"]
    flags = {parameter.name: parameter for parameter in command.parameters}

    assert {"developer", "track", "snippet_key", "input_json"} <= set(flags)
    assert "workflow_id" not in flags
    assert flags["track"].choices is not None
    assert {"full", "ui"} <= set(flags["track"].choices)


def test_per_workflow_flag_values_reach_the_resolver(commands: dict[str, CliCommand]) -> None:
    result = commands["workflow-dsl-demo:sdk_onboarding:inputs"].invoke({"track": "ui"})

    assert result.exit_code == 0
    assert result.data["inputs"]["track"] == "ui"
    assert result.data["inputs"]["developer"] == "Extension developer"


def test_per_workflow_save_command_uses_the_same_flags(commands: dict[str, CliCommand]) -> None:
    save = commands["workflow-dsl-demo:sdk_onboarding:inputs:save"]

    inputs = commands["workflow-dsl-demo:sdk_onboarding:inputs"]
    assert [parameter.name for parameter in save.parameters] == [
        parameter.name for parameter in inputs.parameters
    ]


def test_flag_rules_skip_reserved_and_invalid_names(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(_DEMO_ROOT / "src"))
    from workflow_dsl_demo.workflow_screen.workflow_cli import WorkflowCliCommands

    properties = {
        "json": {"type": "string"},
        "input_json": {"type": "string"},
        "kebab-name": {"type": "string"},
        "amount": {"type": "integer", "description": "How many"},
        "enabled": {"type": "boolean"},
    }
    built = {c.name: c for c in WorkflowCliCommands(FakeInputs(properties)).commands()}
    flags = {p.name: p for p in built["workflow-dsl-demo:demo:inputs"].parameters}

    assert set(flags) == {"amount", "enabled", "input_json"}
    assert flags["amount"].description == "How many"
    assert flags["enabled"].choices == ("true", "false")
    assert flags["amount"].choices is None


def test_workflows_lists_declared_inputs(commands: dict[str, CliCommand]) -> None:
    result = commands["workflow-dsl-demo:workflows"].invoke({})

    assert result.exit_code == 0
    workflows = {item["id"]: item for item in result.data["workflows"]}
    names = [item["name"] for item in workflows["sdk_onboarding"]["inputs"]]
    assert names == ["developer", "track", "snippet_key"]


def test_inputs_uses_defaults_when_no_values_given(commands: dict[str, CliCommand]) -> None:
    result = commands["workflow-dsl-demo:inputs"].invoke({"workflow_id": "sdk_onboarding"})

    assert result.exit_code == 0
    assert result.data["inputs"] == {
        "developer": "Extension developer",
        "track": "full",
        "snippet_key": "workspace-page",
    }


def test_inputs_reads_json_from_file_path(commands: dict[str, CliCommand], tmp_path: Path) -> None:
    input_file = tmp_path / "inputs.json"
    input_file.write_text('{"track": "ui"}', encoding="utf-8")

    result = commands["workflow-dsl-demo:inputs"].invoke(
        {"workflow_id": "sdk_onboarding", "input_json": str(input_file)}
    )

    assert result.exit_code == 0
    assert result.data["inputs"]["track"] == "ui"


def test_inputs_rejects_dash_as_stdin_marker(
    commands: dict[str, CliCommand], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"track": "ui"}'))

    result = commands["workflow-dsl-demo:inputs"].invoke({"workflow_id": "sdk_onboarding", "input_json": "-"})

    assert result.exit_code == 2
    assert "--input-json '-' is neither inline JSON nor an existing file" in result.text
    assert "fix:" in result.text


def test_inputs_reports_bad_value_with_fix_and_usage_exit(commands: dict[str, CliCommand]) -> None:
    result = commands["workflow-dsl-demo:inputs"].invoke(
        {"workflow_id": "sdk_onboarding", "input_json": '{"track": "bogus"}'}
    )

    assert result.exit_code == 2
    assert "track" in result.text
    assert "fix:" in result.text


def test_inputs_reports_unknown_workflow_with_usage_exit(commands: dict[str, CliCommand]) -> None:
    result = commands["workflow-dsl-demo:inputs"].invoke({"workflow_id": "nope"})

    assert result.exit_code == 2
    assert "unknown workflow 'nope'" in result.text


def test_tui_dsl_rejects_token_without_equals(monkeypatch: pytest.MonkeyPatch) -> None:
    extension = _tui_extension(monkeypatch)

    message = extension._handle_dsl(object(), ["sdk_onboarding", "track"])

    assert message == "invalid input 'track': expected key=value"


def test_tui_dsl_reports_bad_value_without_running(monkeypatch: pytest.MonkeyPatch) -> None:
    extension = _tui_extension(monkeypatch)

    message = extension._handle_dsl(object(), ["sdk_onboarding", "track=bogus"])

    assert message.startswith("dsl workflow failed:")
    assert "track" in message


def _tui_extension(monkeypatch: pytest.MonkeyPatch) -> WorkflowDslDemoExtension:
    monkeypatch.syspath_prepend(str(_DEMO_ROOT / "src"))
    from types import SimpleNamespace

    from workflow_dsl_demo.workflow_dsl_demo_ext import WorkflowDslDemoExtension

    extension = WorkflowDslDemoExtension()
    extension.provide_services(SimpleNamespace(root=_DEMO_ROOT, services=None))
    extension._sdk = SimpleNamespace()
    return extension
