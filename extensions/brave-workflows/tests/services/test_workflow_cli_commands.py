"""Headless CLI behaviour of workflow:run and workflow:resume."""

from brave_workflows.kernel.brave_workflows_run_status import RunStatus
from brave_workflows.services.brave_workflows_workflow_cli_commands import WorkflowCliCommands
from brave_workflows.workflow.brave_workflows_workflow_run_result import WorkflowRunResult
from fakes.fake_service import FakeService


def _command(service: FakeService, name: str):
    commands = {command.name: command for command in WorkflowCliCommands(service).commands()}
    return commands[name]


def _result(status: RunStatus, error: str = "") -> WorkflowRunResult:
    return WorkflowRunResult(
        run_id="run-1",
        workflow_id="draft_summary",
        status=status,
        steps={},
        error_message=error,
    )


def test_resume_command_is_registered() -> None:
    names = {command.name for command in WorkflowCliCommands(FakeService(None)).commands()}

    assert {"workflow:list", "workflow:run", "workflow:resume"} <= names


def test_resume_succeeded_returns_zero_exit_code() -> None:
    service = FakeService(_result(RunStatus.SUCCEEDED))

    outcome = _command(service, "workflow:resume").handler({"run_id": "run-1"})

    assert service.resumed == ["run-1"]
    assert outcome.exit_code == 0
    assert "run-1: succeeded" in outcome.text
    assert outcome.data["status"] == "succeeded"


def test_resume_timed_out_returns_run_failed_exit_code() -> None:
    service = FakeService(_result(RunStatus.TIMED_OUT, "harness timed out"))

    outcome = _command(service, "workflow:resume").handler({"run_id": "run-1"})

    assert outcome.exit_code == 1
    assert "timed_out" in outcome.text
    assert "error: harness timed out" in outcome.text


def test_resume_unknown_run_returns_usage_exit_code() -> None:
    service = FakeService(None, error="no checkpoint for run 'run-x'. fix: check the run id")

    outcome = _command(service, "workflow:resume").handler({"run_id": "run-x"})

    assert outcome.exit_code == 2
    assert "no checkpoint" in outcome.text


def test_result_prints_git_changes_and_warnings() -> None:
    result = WorkflowRunResult(
        run_id="run-1",
        workflow_id="draft_summary",
        status=RunStatus.SUCCEEDED,
        steps={},
        git_changes=("out.txt",),
        warnings=("git executable not found. fix: install git",),
    )
    service = FakeService(result)

    outcome = _command(service, "workflow:resume").handler({"run_id": "run-1"})

    assert "warning: git executable not found. fix: install git" in outcome.text
    assert "git changes:\n  out.txt" in outcome.text
    assert outcome.data["git_changes"] == ["out.txt"]
    assert outcome.data["warnings"] == ["git executable not found. fix: install git"]
