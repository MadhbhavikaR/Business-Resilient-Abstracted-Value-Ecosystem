"""Tests for the registry-backed command port used by workflow command steps."""

from __future__ import annotations

import pytest

from brave_core_sdk.cli_command import CliCommand
from brave_core_sdk.cli_parameter import CliParameter
from brave_core_sdk.cli_result import CliResult
from brave_workflows.services.brave_workflows_registry_command_port import RegistryCommandPort
from brave_workflows.workflow.brave_workflows_workflow_step_error import WorkflowStepError


def _echo(inputs: dict[str, str]) -> CliResult:
    return CliResult(text=f"hi {inputs['name']}", data={"name": inputs["name"]})


def _failing(_inputs: dict[str, str]) -> CliResult:
    return CliResult(text="boom", exit_code=3)


def _commands() -> tuple[CliCommand, ...]:
    name = CliParameter(name="name", description="Who to greet.", required=True)
    return (
        CliCommand(name="demo:echo", summary="Echo a name.", handler=_echo, parameters=(name,)),
        CliCommand(name="demo:fail", summary="Always fails.", handler=_failing),
    )


def test_registered_command_runs_and_returns_result() -> None:
    port = RegistryCommandPort(_commands)

    result = port.execute("demo:echo", {"name": "Ada"})

    assert result == {"text": "hi Ada", "data": {"name": "Ada"}, "exit_code": 0}


def test_unregistered_command_is_rejected_with_fix() -> None:
    port = RegistryCommandPort(_commands)

    with pytest.raises(WorkflowStepError, match="not registered.*fix:"):
        port.execute("demo:missing", {})


def test_undeclared_parameter_is_rejected() -> None:
    port = RegistryCommandPort(_commands)

    with pytest.raises(WorkflowStepError, match="rejected its inputs: unknown input.*extra.*fix:"):
        port.execute("demo:echo", {"name": "Ada", "extra": "x"})


def test_missing_required_parameter_is_rejected() -> None:
    port = RegistryCommandPort(_commands)

    with pytest.raises(WorkflowStepError, match="missing required input"):
        port.execute("demo:echo", {})


def test_non_zero_exit_fails_the_step() -> None:
    port = RegistryCommandPort(_commands)

    with pytest.raises(WorkflowStepError, match="exited with code 3"):
        port.execute("demo:fail", {})


def test_scalar_arguments_are_converted_to_text() -> None:
    seen: list[dict[str, str]] = []

    def _capture(inputs: dict[str, str]) -> CliResult:
        seen.append(inputs)
        return CliResult(text="ok")

    flag = CliParameter(name="force", description="Force the run.")
    count = CliParameter(name="count", description="How many.")
    command = CliCommand(
        name="demo:scalars", summary="Take scalars.", handler=_capture, parameters=(flag, count)
    )

    RegistryCommandPort(lambda: (command,)).execute("demo:scalars", {"force": True, "count": 4})

    assert seen == [{"force": "true", "count": "4"}]


def test_object_argument_is_rejected() -> None:
    port = RegistryCommandPort(_commands)

    with pytest.raises(WorkflowStepError, match="must be a string, number, or boolean"):
        port.execute("demo:echo", {"name": {"nested": 1}})


def test_registry_is_read_on_each_call() -> None:
    current: list[tuple[CliCommand, ...]] = [()]
    port = RegistryCommandPort(lambda: current[0])

    with pytest.raises(WorkflowStepError, match="not registered"):
        port.execute("demo:echo", {"name": "Ada"})

    current[0] = _commands()

    assert port.execute("demo:echo", {"name": "Ada"})["text"] == "hi Ada"
