"""Runner behaviour: control flow, retries, budgets, cancellation, and events."""

import logging
from dataclasses import replace
from pathlib import Path

from workflows.composition.workflows_workflow_runner_factory import WorkflowRunnerFactory
from workflows.git.workflows_disabled_git_transaction import DisabledGitTransaction
from workflows.git.workflows_git_transaction import GitTransaction
from workflows.kernel.workflows_cancel_token import CancelToken
from workflows.kernel.workflows_execution_budget import ExecutionBudget
from workflows.kernel.workflows_file_checkpoint_store import FileCheckpointStore
from workflows.kernel.workflows_memory_run_event_sink import MemoryRunEventSink
from workflows.kernel.workflows_run_event_type import RunEventType
from workflows.kernel.workflows_run_status import RunStatus
from workflows.kernel.workflows_system_clock import SystemClock
from workflows.kernel.workflows_uuid_id_source import UuidIdSource
from workflows.settings.workflows_workflow_settings import WorkflowSettings
from workflows.workflow.workflows_capability_step_handler import CapabilityStepHandler
from workflows.workflow.workflows_command_step_handler import CommandStepHandler
from workflows.workflow.workflows_harness_step_handler import HarnessStepHandler
from workflows.workflow.workflows_harness_step_policy import HarnessStepPolicy
from workflows.workflow.workflows_json_reply_parser import JsonReplyParser
from workflows.workflow.workflows_json_schema_validator import JsonSchemaValidator
from workflows.workflow.workflows_operation_parser import OperationParser
from workflows.workflow.workflows_step_handler_registry import StepHandlerRegistry
from workflows.workflow.workflows_template_renderer import TemplateRenderer
from workflows.workflow.workflows_unavailable_command_port import UnavailableCommandPort
from workflows.workflow.workflows_validate_step_handler import ValidateStepHandler
from workflows.workflow.workflows_workflow_run_request import WorkflowRunRequest
from workflows.workflow.workflows_workflow_runner import WorkflowRunner
from brave_core_sdk.workflow import ServerlessWorkflowCatalog
from fakes.no_capability_port import NoCapabilityPort
from fakes.recording_git_transaction import RecordingGitTransaction
from fakes.scripted_harness_port import ScriptedHarnessPort, outcome

_HARNESS = "fake"

_ONE_STATE_WORKFLOW = """
id: one_state
name: One state
version: "1.0.0"
specVersion: "0.8"
start: Draft
states:
  - name: Draft
    type: operation
    actions:
      - functionRef:
          refName: draft
          arguments:
            prompt: "Say ${ .inputs.topic }"
            outputSchema:
              type: object
              required: [title]
              properties:
                title:
                  type: string
            maxAttempts: 2
    end: true
functions:
  - name: draft
    operation: brave://harness/invoke
"""

_GOOD = outcome("completed", text='{"title": "T"}')
_BAD = outcome("completed", text='{"other": 1}')


def _definition(tmp_path: Path):
    (tmp_path / "one_state.yaml").write_text(_ONE_STATE_WORKFLOW, encoding="utf-8")
    return ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("one_state")


def _runner(harness: ScriptedHarnessPort) -> WorkflowRunner:
    policy = HarnessStepPolicy(default_harness=_HARNESS, timeout_seconds=30, max_attempts=3)
    validator = JsonSchemaValidator()
    handlers = StepHandlerRegistry(
        [
            CapabilityStepHandler(NoCapabilityPort()),
            CommandStepHandler(UnavailableCommandPort()),
            ValidateStepHandler(validator),
            HarnessStepHandler(harness, policy, JsonReplyParser(), validator),
        ]
    )
    return WorkflowRunner(handlers, TemplateRenderer(), OperationParser())


def _request(tmp_path: Path, definition, budget: ExecutionBudget, token: CancelToken):
    sink = MemoryRunEventSink()
    request = WorkflowRunRequest(
        definition=definition,
        run_id="run-test",
        inputs={"topic": "BRAVE"},
        budget=budget,
        cancel_token=token,
        clock=SystemClock(),
        id_source=UuidIdSource(),
        checkpoint_store=FileCheckpointStore(tmp_path / "runs"),
        sinks=[sink],
    )
    return request, sink


def test_valid_output_succeeds_and_renders_prompt(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    definition = _definition(tmp_path)
    request, sink = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.steps["Draft"]["data"] == {"title": "T"}
    assert harness.requests[0]["prompt"].startswith("Say BRAVE")
    assert "JSON Schema" in harness.requests[0]["prompt"]
    assert harness.requests[0]["output_schema"]["required"] == ["title"]
    types = [event.event_type for event in sink.events]
    assert types[0] == RunEventType.WORKFLOW_STARTED.value
    assert types[-1] == RunEventType.WORKFLOW_COMPLETED.value


def test_schema_mismatch_retries_then_succeeds(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_BAD, _GOOD])
    request, _ = _request(tmp_path, _definition(tmp_path), ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert len(harness.requests) == 2
    assert request.budget.ai_attempts_spent == 2


def test_schema_mismatch_on_every_attempt_fails(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_BAD, _BAD])
    request, _ = _request(tmp_path, _definition(tmp_path), ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.FAILED
    assert len(harness.requests) == 2


def test_harness_failure_fails_run(tmp_path: Path) -> None:
    failed = outcome("failed", error_message="boom")
    harness = ScriptedHarnessPort(_HARNESS, [failed])
    request, _ = _request(tmp_path, _definition(tmp_path), ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.FAILED
    assert "boom" in result.error_message
    assert len(harness.requests) == 1


def test_ai_attempt_budget_stops_retries(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_BAD, _GOOD])
    request, _ = _request(tmp_path, _definition(tmp_path), ExecutionBudget(max_ai_attempts=1), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.FAILED
    assert len(harness.requests) == 1


def test_cancel_before_run_cancels_run(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    token = CancelToken()
    token.cancel()
    request, _ = _request(tmp_path, _definition(tmp_path), ExecutionBudget(), token)

    result = _runner(harness).run(request)

    assert result.status is RunStatus.CANCELLED
    assert harness.requests == []


def test_factory_builds_runner_for_configured_settings(tmp_path: Path) -> None:
    settings = WorkflowSettings.from_config({}, tmp_path)
    runner = WorkflowRunnerFactory(settings, NoCapabilityPort()).create()
    assert isinstance(runner, WorkflowRunner)


_GOOD_SUMMARY = outcome("completed", text='{"title": "BRAVE", "summary": "A workflow runtime."}')


def test_sample_workflow_runs_draft_then_verify(tmp_path: Path) -> None:
    workflows_dir = Path(__file__).resolve().parents[2] / "workflows"
    definition = ServerlessWorkflowCatalog.load_from_directory(workflows_dir).get("draft_summary")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD_SUMMARY])
    request = WorkflowRunRequest(
        definition=definition,
        run_id="run-sample",
        inputs={"topic": "BRAVE", "max_words": "120"},
        budget=ExecutionBudget(),
        cancel_token=CancelToken(),
        clock=SystemClock(),
        id_source=UuidIdSource(),
        checkpoint_store=FileCheckpointStore(tmp_path / "runs"),
        sinks=[MemoryRunEventSink()],
    )

    result = _runner(harness).run(request)

    assert result.steps["verify"]["valid"] is True


def _git_request(tmp_path: Path, git: GitTransaction):
    request, sink = _request(tmp_path, _definition(tmp_path), ExecutionBudget(), CancelToken())
    return replace(request, git_transaction=git), sink


def test_git_layer_begins_and_finishes_around_run(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    git = RecordingGitTransaction()
    request, sink = _git_request(tmp_path, git)

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert git.calls == ["begin", "finish"]
    assert result.git_changes == ("out.txt",)
    assert result.warnings == ()
    types = [event.event_type for event in sink.events]
    assert RunEventType.GIT_CHANGES_RECORDED.value in types
    assert types.index(RunEventType.GIT_CHANGES_RECORDED.value) < types.index(
        RunEventType.WORKFLOW_COMPLETED.value
    )


def test_disabled_git_layer_emits_event_and_warning(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    disabled = DisabledGitTransaction("git executable not found. fix: install git")
    request, sink = _git_request(tmp_path, disabled)

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.git_changes == ()
    assert result.warnings == ("git executable not found. fix: install git",)
    types = [event.event_type for event in sink.events]
    assert RunEventType.GIT_DISABLED.value in types
    assert RunEventType.GIT_CHANGES_RECORDED.value not in types


def test_git_begin_failure_fails_the_run(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    failing = RecordingGitTransaction(begin_error="begin broke. fix: check git")
    request, _ = _git_request(tmp_path, failing)

    result = _runner(harness).run(request)

    assert result.status is RunStatus.FAILED
    assert "begin broke" in result.error_message
    assert harness.requests == []


def test_git_finish_failure_is_a_warning_not_an_error(tmp_path: Path, caplog) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    git = RecordingGitTransaction(finish_error="finish broke. fix: check git")
    request, _ = _git_request(tmp_path, git)

    with caplog.at_level(logging.ERROR, logger="workflows.workflow.workflows_workflow_runner"):
        result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.warnings == ("finish broke. fix: check git",)
    assert "finish broke" in caplog.text
