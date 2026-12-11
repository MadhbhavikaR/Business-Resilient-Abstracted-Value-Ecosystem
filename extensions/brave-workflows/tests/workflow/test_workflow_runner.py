"""Runner behaviour: control flow, retries, budgets, cancellation, and events."""

import copy
import json
import logging
import pytest
import threading
import time
import uuid
from dataclasses import replace
from types import SimpleNamespace
from pathlib import Path

from brave_workflows.composition.brave_workflows_workflow_runner_factory import WorkflowRunnerFactory
from brave_workflows.git.brave_workflows_disabled_git_transaction import DisabledGitTransaction
from brave_workflows.git.brave_workflows_git_transaction import GitTransaction
from brave_workflows.kernel.brave_workflows_cancel_token import CancelToken
from brave_workflows.kernel.brave_workflows_execution_budget import ExecutionBudget
from brave_workflows.kernel.brave_workflows_file_checkpoint_store import FileCheckpointStore
from brave_workflows.kernel.brave_workflows_memory_run_event_sink import MemoryRunEventSink
from brave_workflows.kernel.brave_workflows_run_event_type import RunEventType
from brave_workflows.kernel.brave_workflows_run_status import RunStatus
from brave_workflows.kernel.brave_workflows_system_clock import SystemClock
from brave_workflows.kernel.brave_workflows_uuid_id_source import UuidIdSource
from brave_workflows.settings.brave_workflows_workflow_settings import WorkflowSettings
from brave_workflows.workflow.brave_workflows_capability_port import CapabilityPort
from brave_workflows.workflow.brave_workflows_capability_step_handler import CapabilityStepHandler
from brave_workflows.workflow.brave_workflows_run_port import (
    ProcessHandle,
    ProcessResult,
    ProcessStatus,
    RunPort,
)
from brave_workflows.workflow.brave_workflows_event_port import (
    EventDelivery,
    WorkflowEventPort,
    WorkflowEventSubscription,
)
from brave_workflows.workflow.brave_workflows_command_step_handler import CommandStepHandler
from brave_workflows.workflow.brave_workflows_harness_step_handler import HarnessStepHandler
from brave_workflows.workflow.brave_workflows_http_step_handler import HttpStepHandler
from brave_workflows.workflow.brave_workflows_harness_step_policy import HarnessStepPolicy
from brave_workflows.workflow.brave_workflows_json_reply_parser import JsonReplyParser
from brave_workflows.workflow.brave_workflows_json_schema_validator import JsonSchemaValidator
from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
from brave_workflows.workflow.brave_workflows_step_handler_registry import StepHandlerRegistry
from brave_workflows.workflow.brave_workflows_resume_point import ResumePoint
from brave_workflows.workflow.brave_workflows_run_position import RunPosition
from brave_workflows.workflow.brave_workflows_template_renderer import TemplateRenderer
from brave_workflows.workflow.brave_workflows_unavailable_command_port import UnavailableCommandPort
from brave_workflows.workflow.brave_workflows_validate_step_handler import ValidateStepHandler
from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_workflows.workflow.brave_workflows_workflow_timeout_error import WorkflowTimeoutError
from brave_workflows.workflow.brave_workflows_workflow_run_request import WorkflowRunRequest
from brave_workflows.workflow.brave_workflows_workflow_runner import WorkflowRunner
import brave_workflows.workflow.brave_workflows_task_tree_executor as task_tree_executor_module
from brave_workflows.workflow.brave_workflows_task_tree_executor import WorkflowTaskExecutor
from brave_core_sdk.workflow import ServerlessWorkflowCatalog
from fakes.no_capability_port import NoCapabilityPort
from fakes.recording_git_transaction import RecordingGitTransaction
from fakes.scripted_harness_port import ScriptedHarnessPort, outcome

_HARNESS = "fake"

_ONE_STATE_WORKFLOW = """
document:
  dsl: "1.0.0"
  namespace: brave
  name: one-state
  version: "1.0.0"
do:
  - Draft:
      call: brave://harness/invoke
      with:
        prompt: "Say ${ .topic }"
        outputSchema:
          type: object
          required: [title]
          properties:
            title:
              type: string
        maxAttempts: 2
      output:
        as: "${ . }"
      then: end
"""

_GOOD = outcome("completed", text='{"title": "T"}')
_BAD = outcome("completed", text='{"other": 1}')


def _definition(tmp_path: Path):
    (tmp_path / "one-state.yaml").write_text(_ONE_STATE_WORKFLOW, encoding="utf-8")
    return ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("one-state")


def _runner(
    harness: ScriptedHarnessPort,
    http_handler: HttpStepHandler | None = None,
    event_port: WorkflowEventPort | None = None,
    run_port: RunPort | None = None,
) -> WorkflowRunner:
    policy = HarnessStepPolicy(default_harness=_HARNESS, timeout_seconds=30, max_attempts=3)
    validator = JsonSchemaValidator()
    registered_handlers = [
        CapabilityStepHandler(NoCapabilityPort()),
        CommandStepHandler(UnavailableCommandPort()),
        ValidateStepHandler(validator),
        HarnessStepHandler(harness, policy, JsonReplyParser(), validator),
    ]
    if http_handler is not None:
        registered_handlers.append(http_handler)
    handlers = StepHandlerRegistry(registered_handlers)
    return WorkflowRunner(handlers, TemplateRenderer(), OperationParser(), event_port, run_port)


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


def test_mcp_servers_step_argument_is_forwarded_to_the_harness(tmp_path: Path) -> None:
    workflow = _ONE_STATE_WORKFLOW.replace(
        "        maxAttempts: 2\n",
        "        maxAttempts: 2\n        mcpServers:\n          - name: sar\n            command: sar-mcp\n",
    )
    (tmp_path / "one-state.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("one-state")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert harness.requests[0]["mcp_servers"] == [{"name": "sar", "command": "sar-mcp"}]


def test_step_without_mcp_servers_sends_none(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    definition = _definition(tmp_path)
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    _runner(harness).run(request)

    assert harness.requests[0]["mcp_servers"] is None


def test_harness_error_with_fix_line_is_reported_without_a_second_hint(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])

    def unsupported() -> None:
        raise WorkflowError(
            "capability 'agents.invoke.fake:invoke' failed: fake does not support mcp_servers. "
            "fix: remove mcpServers from the step."
        )

    harness.before_next_invoke(unsupported)
    definition = _definition(tmp_path)
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.FAILED
    assert result.error_message.count("fix:") == 1
    assert "does not support mcp_servers" in result.error_message


def test_valid_output_succeeds_and_renders_prompt(tmp_path: Path) -> None:
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    definition = _definition(tmp_path)
    request, sink = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.steps["Draft"]["data"] == {"title": "T"}
    assert harness.requests[0]["prompt"].startswith("Say BRAVE")
    assert "JSON Schema" in harness.requests[0]["prompt"]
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
    definition = ServerlessWorkflowCatalog.load_from_directory(workflows_dir).get("draft-summary")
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

    with caplog.at_level(logging.ERROR, logger="brave_workflows.workflow.brave_workflows_workflow_runner"):
        result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.warnings == ("finish broke. fix: check git",)
    assert "finish broke" in caplog.text


def test_standard_http_call_runs_through_the_workflow_runner(tmp_path: Path) -> None:
    class Response:
        status_code = 200
        headers = {"Content-Type": "application/json"}
        content = b'{"ok": true}'
        text = '{"ok": true}'

        @staticmethod
        def json():
            return {"ok": True}

    class Session:
        def request(self, method, url, **kwargs):
            assert method == "GET"
            assert url == "https://example.test/status"
            assert kwargs["allow_redirects"] is False
            return Response()

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: http-runner
  version: "1.0.0"
do:
  - request:
      call: http
      with:
        method: get
        endpoint: https://example.test/status
      output:
        as: "${ .steps.request }"
      then: end
"""
    (tmp_path / "http-runner.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("http-runner")
    harness = ScriptedHarnessPort(_HARNESS, [])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness, HttpStepHandler(session=Session())).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.steps["request"] == {"ok": True}


def test_nested_do_uses_shared_context_and_checkpoints_task_paths(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: nested-scope
  version: "1.0.0"
do:
  - prepare:
      set:
        greeting: '${ .topic + " ready" }'
  - nested:
      do:
        - Draft:
            call: brave://harness/invoke
            with:
              prompt: "${ $context.greeting }"
              outputSchema:
                type: object
                required: [title]
                properties:
                  title:
                    type: string
            output:
              as: "${ . }"
  - stop:
      switch:
        - finish:
            when: '${ $context.greeting == "BRAVE ready" }'
            then: end
  - unreachable:
      call: brave://harness/invoke
      with:
        prompt: "must not execute"
      then: end
"""
    (tmp_path / "nested-scope.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("nested-scope")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")

    assert result.status is RunStatus.SUCCEEDED
    assert harness.requests[0]["prompt"].startswith("BRAVE ready")
    assert "Draft" in result.steps
    assert checkpoint is not None
    assert "0" in checkpoint["completedTaskPaths"]
    assert "1/do/0" in checkpoint["completedTaskPaths"]
    assert "2" in checkpoint["completedTaskPaths"]
    assert "3" not in checkpoint["completedTaskPaths"]


def test_task_if_false_skips_call_and_continues(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: conditional-task
  version: "1.0.0"
do:
  - skipped:
      if: "${ .enabled }"
      call: brave://harness/invoke
      with:
        prompt: "must not execute"
  - done:
      call: brave://harness/invoke
      with:
        prompt: "executed"
      then: end
"""
    (tmp_path / "conditional.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("conditional-task")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    request = replace(request, inputs={"enabled": False})

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert len(harness.requests) == 1
    assert harness.requests[0]["prompt"] == "executed"


def test_for_task_runs_nested_tasks_in_isolated_iteration_scopes(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: loop-scope
  version: "1.0.0"
do:
  - eachItem:
      for:
        each: item
        at: index
        in: "${ .items }"
      do:
        - process:
            call: brave://harness/invoke
            with:
              prompt: "${ $input }"
              outputSchema:
                type: object
                required: [title]
                properties:
                  title:
                    type: string
"""
    (tmp_path / "loop-scope.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("loop-scope")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD, _GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    request = replace(request, inputs={"items": ["first", "second"]})

    result = _runner(harness).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")

    assert result.status is RunStatus.SUCCEEDED
    assert [item["prompt"].split("\n\nReply with JSON only.", 1)[0] for item in harness.requests] == [
        "first",
        "second",
    ]
    assert checkpoint is not None
    assert "0/i0/do/0" in checkpoint["completedTaskPaths"]
    assert "0/i1/do/0" in checkpoint["completedTaskPaths"]
    assert "0" in checkpoint["completedTaskPaths"]


class _MemoryEventSubscription(WorkflowEventSubscription):
    def __init__(self, deliveries: list[EventDelivery]) -> None:
        self._deliveries = list(deliveries)
        self.closed = False

    def receive(self, timeout_seconds: float | None = None) -> EventDelivery | None:
        return self._deliveries.pop(0) if self._deliveries else None

    def close(self) -> None:
        self.closed = True


class _MemoryEventPort(WorkflowEventPort):
    def __init__(self, events: list[dict] | None = None) -> None:
        self.published: list[dict] = []
        self.acknowledged = 0
        self.rejected = 0
        self._events = list(events or [])
        self.last_subscription_id: str | None = None
        self.checkpoint_store: FileCheckpointStore | None = None
        self.run_id = "run-test"
        self.acknowledgement_checkpoint_verified = True

    def publish(self, event: dict) -> None:
        self.published.append(event)

    def subscribe(self, subscription_id: str) -> WorkflowEventSubscription:
        self.last_subscription_id = subscription_id

        def acknowledge(event_id: str) -> None:
            if self.checkpoint_store is not None:
                checkpoint = self.checkpoint_store.load(self.run_id)
                task_path = subscription_id.split(":", 1)[1]
                progress = (
                    checkpoint.get("workflowContext", {}).get("eventProgress", {}).get(task_path, {})
                    if checkpoint is not None
                    else {}
                )
                if event_id not in progress.get("deliveryIds", []):
                    self.acknowledgement_checkpoint_verified = False
            self.acknowledged += 1

        deliveries = [
            EventDelivery(
                event=event,
                _acknowledge=lambda event_id=str(event["id"]): acknowledge(event_id),
                _reject=lambda: setattr(self, "rejected", self.rejected + 1),
                delivery_id=str(event["id"]),
            )
            for event in self._events
        ]
        return _MemoryEventSubscription(deliveries)


def test_task_input_mapping_uses_previous_task_output_and_validates_schema(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: task-input-flow
  version: "1.0.0"
do:
  - prepare:
      set:
        message: hello
  - consume:
      input:
        from: "${ .message }"
        schema:
          document:
            type: string
      call: brave://harness/invoke
      with:
        prompt: "${ . }"
        outputSchema:
          type: object
          required: [title]
          properties:
            title:
              type: string
      then: end
"""
    (tmp_path / "task-input-flow.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("task-input-flow")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert harness.requests[0]["prompt"].startswith("hello")


def test_host_runtime_descriptors_are_available_to_task_output_and_not_checkpointed(
    tmp_path: Path,
) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: runtime-descriptors
  version: "1.0.0"
do:
  - prepare:
      set:
        ready: true
      output:
        as: >-
          ${ {
            secretAvailable: ($secrets.apiToken == "host-only-secret"),
            authorized: ($authorization.subject == "workflow-service")
          } }
"""
    (tmp_path / "runtime-descriptors.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("runtime-descriptors")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    request = replace(
        request,
        secrets={"apiToken": "host-only-secret"},
        authorization={"subject": "workflow-service"},
    )

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.output == {"secretAvailable": True, "authorized": True}
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    serialized = json.dumps(checkpoint)
    assert "host-only-secret" not in serialized
    assert "workflow-service" not in serialized
    assert "secrets" not in checkpoint.get("workflowContext", {})
    assert "authorization" not in checkpoint.get("workflowContext", {})


def test_workflow_request_rejects_non_json_runtime_descriptors(tmp_path: Path) -> None:
    definition = _definition(tmp_path)
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    with pytest.raises(ValueError, match="workflow runtime secrets must contain JSON-compatible values"):
        replace(request, secrets={"token": object()})

    with pytest.raises(ValueError, match="workflow runtime authorization must be a mapping with string keys"):
        replace(request, authorization={1: "invalid"})


def test_workflow_output_is_transformed_and_schema_validated(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: workflow-output
  version: "1.0.0"
do:
  - prepare:
      set:
        answer: ready
output:
  as: "${ $context.answer }"
  schema:
    document:
      type: string
"""
    (tmp_path / "workflow-output.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("workflow-output")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.output == "ready"


def test_run_task_delegates_to_host_adapter_and_projects_return_value(tmp_path: Path) -> None:
    class FakeRunPort(RunPort):
        def __init__(self) -> None:
            self.configuration: dict | None = None

        def execute(self, configuration: dict) -> ProcessResult:
            self.configuration = configuration
            return ProcessResult(stdout="completed", stderr="", code=0)

        def start(self, configuration: dict, idempotency_key: str) -> ProcessHandle:
            raise AssertionError("awaited run must not call start")

        def get_result(self, process_id: str) -> ProcessResult | None:
            raise AssertionError("awaited run must not poll")

        def set_expiry(self, process_id, expires_at):
            raise AssertionError("awaited run must not set expiry")

        def cleanup_orphans(self, run_id, active_idempotency_keys):
            self.cleanup_calls = getattr(self, "cleanup_calls", [])
            self.cleanup_calls.append((run_id, set(active_idempotency_keys)))

        def cancel_run(self, run_id, reason):
            self.cancelled_runs = getattr(self, "cancelled_runs", [])
            self.cancelled_runs.append((run_id, reason))

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: run-task
  version: "1.0.0"
do:
  - execute:
      run:
        container:
          image: example/worker:1
          command: run-job
        return: all
      then: end
"""
    (tmp_path / "run-task.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("run-task")
    run_port = FakeRunPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=run_port).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert run_port.configuration is not None
    assert run_port.configuration["container"]["image"] == "example/worker:1"
    assert result.steps["execute"] == {"stdout": "completed", "stderr": "", "code": 0}


def test_run_adapter_exception_fails_run_and_cancels_owned_processes(tmp_path: Path) -> None:
    class FailingRunPort(RunPort):
        def execute(self, configuration):
            raise OSError("host process service unavailable")

        def start(self, configuration, idempotency_key):
            raise AssertionError("awaited run must not start asynchronously")

        def get_result(self, process_id):
            raise AssertionError("awaited run must not poll")

        def set_expiry(self, process_id, expires_at):
            raise AssertionError("awaited run must not set expiry")

        def cleanup_orphans(self, run_id, active_idempotency_keys):
            self.cleanup_calls = getattr(self, "cleanup_calls", [])
            self.cleanup_calls.append((run_id, set(active_idempotency_keys)))

        def cancel_run(self, run_id, reason):
            self.cancelled_runs = getattr(self, "cancelled_runs", [])
            self.cancelled_runs.append((run_id, reason))

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: run-adapter-failure
  version: "1.0.0"
do:
  - execute:
      run:
        shell:
          command: "echo hello"
"""
    (tmp_path / "run-adapter-failure.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("run-adapter-failure")
    port = FailingRunPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(request)

    assert result.status is RunStatus.FAILED
    assert "workflow runtime adapter failed: host process service unavailable" in result.error_message
    assert port.cancelled_runs == [("run-test", "host process service unavailable")]


def test_non_awaited_run_starts_and_checkpoints_handle(tmp_path: Path) -> None:
    class AsyncPort(RunPort):
        def __init__(self):
            self.handles = {}

        def execute(self, configuration):
            raise AssertionError("non-awaited run must not block")

        def start(self, configuration, idempotency_key):
            return self.handles.setdefault(idempotency_key, ProcessHandle("process-1"))

        def set_expiry(self, process_id, expires_at):
            self.expiries = getattr(self, "expiries", [])
            self.expiries.append((process_id, expires_at))

        def cleanup_orphans(self, run_id, active_idempotency_keys):
            self.cleanup_calls = getattr(self, "cleanup_calls", [])
            self.cleanup_calls.append((run_id, set(active_idempotency_keys)))

        def cancel_run(self, run_id, reason):
            self.cancelled_runs = getattr(self, "cancelled_runs", [])
            self.cancelled_runs.append((run_id, reason))

        def get_result(self, process_id):
            return None

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: async-run
  version: "1.0.0"
do:
  - launch:
      run:
        await: false
        script:
          language: python
          code: "print('hello')"
  - finish:
      set:
        done: true
"""
    (tmp_path / "async-run.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("async-run")
    port = AsyncPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    result = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert result.status is RunStatus.SUCCEEDED
    assert len(port.handles) == 1
    assert checkpoint is not None
    progress = checkpoint["workflowContext"]["runProgress"]["0"]
    assert progress["status"] == "running"
    assert progress["processId"] == "process-1"
    assert progress["idempotencyKey"] == "run-test:0"
    assert port.cleanup_calls == [("run-test", set())]


def test_non_awaited_run_retries_start_with_same_key_after_interruption(tmp_path: Path) -> None:
    class IdempotentPort(RunPort):
        def __init__(self):
            self.launches = {}
            self.calls = 0
            self.interrupt = True

        def execute(self, configuration):
            raise AssertionError("non-awaited run must not block")

        def start(self, configuration, idempotency_key):
            self.calls += 1
            handle = self.launches.setdefault(idempotency_key, ProcessHandle("stable-process"))
            if self.interrupt:
                self.interrupt = False
                raise KeyboardInterrupt("simulated process interruption after host accepted process")
            return handle

        def set_expiry(self, process_id, expires_at):
            self.expiries = getattr(self, "expiries", [])
            self.expiries.append((process_id, expires_at))

        def cleanup_orphans(self, run_id, active_idempotency_keys):
            self.cleanup_calls = getattr(self, "cleanup_calls", [])
            self.cleanup_calls.append((run_id, set(active_idempotency_keys)))

        def cancel_run(self, run_id, reason):
            self.cancelled_runs = getattr(self, "cancelled_runs", [])
            self.cancelled_runs.append((run_id, reason))

        def get_result(self, process_id):
            return None

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: async-run-restart
  version: "1.0.0"
do:
  - launch:
      run:
        await: false
        shell:
          command: "echo hello"
"""
    (tmp_path / "async-run-restart.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("async-run-restart")
    port = IdempotentPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    with pytest.raises(KeyboardInterrupt, match="simulated process interruption"):
        _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    assert checkpoint["workflowContext"]["runProgress"]["0"]["status"] == "starting"
    resume_point = ResumePoint.from_checkpoint(checkpoint)
    resumed_request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    resumed_request = replace(resumed_request, resume_point=resume_point)
    resumed = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(resumed_request)
    assert resumed.status is RunStatus.SUCCEEDED
    assert port.calls == 2
    assert len(port.launches) == 1
    assert port.cleanup_calls == [("run-test", set()), ("run-test", {"run-test:0"})]
    final_checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert final_checkpoint is not None
    assert final_checkpoint["workflowContext"]["runProgress"]["0"]["processId"] == "stable-process"


def test_non_awaited_run_reconciles_process_completion_on_resume(tmp_path: Path) -> None:
    class ReconcilingPort(RunPort):
        def __init__(self):
            self.started = 0
            self.lookups = []

        def execute(self, configuration):
            raise AssertionError("non-awaited run must not block")

        def start(self, configuration, idempotency_key):
            self.started += 1
            return ProcessHandle("process-done")

        def set_expiry(self, process_id, expires_at):
            self.expiries = getattr(self, "expiries", [])
            self.expiries.append((process_id, expires_at))

        def cleanup_orphans(self, run_id, active_idempotency_keys):
            self.cleanup_calls = getattr(self, "cleanup_calls", [])
            self.cleanup_calls.append((run_id, set(active_idempotency_keys)))

        def cancel_run(self, run_id, reason):
            self.cancelled_runs = getattr(self, "cancelled_runs", [])
            self.cancelled_runs.append((run_id, reason))

        def get_result(self, process_id):
            self.lookups.append(process_id)
            return ProcessResult(stdout="done", stderr="", code=0)

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: async-run-reconcile
  version: "1.0.0"
do:
  - launch:
      run:
        await: false
        script:
          language: python
          code: "print('hello')"
"""
    (tmp_path / "async-run-reconcile.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("async-run-reconcile")
    port = ReconcilingPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    first = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert first.status is RunStatus.SUCCEEDED
    assert checkpoint is not None
    resume_point = ResumePoint.from_checkpoint(checkpoint)
    resumed_request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    resumed_request = replace(resumed_request, resume_point=resume_point)
    resumed = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(resumed_request)
    assert resumed.status is RunStatus.SUCCEEDED
    assert port.started == 1
    assert port.lookups == ["process-done"]
    final_checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert final_checkpoint is not None
    progress = final_checkpoint["workflowContext"]["runProgress"]["0"]
    assert progress["status"] == "completed"
    assert progress["result"] == {"stdout": "done", "stderr": "", "code": 0}
    assert port.cleanup_calls == [("run-test", set()), ("run-test", {"run-test:0"})]


def test_non_awaited_run_expiry_uses_task_deadline(tmp_path: Path) -> None:
    class ExpiringPort(RunPort):
        def __init__(self):
            self.expiries = []

        def execute(self, configuration):
            raise AssertionError("non-awaited run must not block")

        def start(self, configuration, idempotency_key):
            return ProcessHandle("expiring-process")

        def get_result(self, process_id):
            return None

        def set_expiry(self, process_id, expires_at):
            self.expiries.append((process_id, expires_at))

        def cleanup_orphans(self, run_id, active_idempotency_keys):
            return None

        def cancel_run(self, run_id, reason):
            return None

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: expiring-run
  version: "1.0.0"
do:
  - launch:
      timeout:
        after: PT1M
      run:
        await: false
        shell:
          command: "echo hello"
"""
    (tmp_path / "expiring-run.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("expiring-run")
    port = ExpiringPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    result = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(request)
    assert result.status is RunStatus.SUCCEEDED
    assert len(port.expiries) == 1
    assert port.expiries[0][0] == "expiring-process"
    assert port.expiries[0][1].endswith("+00:00")


def test_non_awaited_run_processes_cancel_when_workflow_is_cancelled(tmp_path: Path) -> None:
    class CancellingPort(RunPort):
        def __init__(self, token):
            self.token = token
            self.cancelled = []

        def execute(self, configuration):
            raise AssertionError("non-awaited run must not block")

        def start(self, configuration, idempotency_key):
            self.token.cancel()
            return ProcessHandle("cancel-me")

        def get_result(self, process_id):
            return None

        def set_expiry(self, process_id, expires_at):
            return None

        def cleanup_orphans(self, run_id, active_idempotency_keys):
            return None

        def cancel_run(self, run_id, reason):
            self.cancelled.append((run_id, reason))

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: cancel-async-run
  version: "1.0.0"
do:
  - launch:
      run:
        await: false
        shell:
          command: "echo hello"
  - next:
      set:
        done: true
"""
    (tmp_path / "cancel-async-run.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("cancel-async-run")
    token = CancelToken()
    port = CancellingPort(token)
    request, _ = _request(tmp_path, definition, ExecutionBudget(), token)
    result = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(request)
    assert result.status is RunStatus.CANCELLED
    assert len(port.cancelled) == 1
    assert port.cancelled[0][0] == "run-test"


def test_emit_publishes_a_cloud_event_envelope(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: emit-event
  version: "1.0.0"
do:
  - publish:
      emit:
        event:
          with:
            source: https://brave.example/workflows
            type: brave.workflow.completed
            data:
              result: ready
      then: end
"""
    (tmp_path / "emit-event.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("emit-event")
    event_port = _MemoryEventPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, []), event_port=event_port).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert len(event_port.published) == 1
    assert event_port.published[0]["specversion"] == "1.0"
    assert event_port.published[0]["id"]
    assert event_port.published[0]["type"] == "brave.workflow.completed"


def test_listen_consumes_matching_event_and_checkpoints_before_ack(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: listen-event
  version: "1.0.0"
do:
  - waitForReady:
      listen:
        to:
          one:
            with:
              type: brave.workflow.ready
        read: data
      then: end
"""
    (tmp_path / "listen-event.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("listen-event")
    event_port = _MemoryEventPort(
        [
            {
                "id": "event-1",
                "specversion": "1.0",
                "source": "https://brave.example",
                "type": "brave.workflow.ready",
                "data": {"ready": True},
            }
        ]
    )
    event_port.checkpoint_store = FileCheckpointStore(tmp_path / "runs")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, []), event_port=event_port).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")

    assert result.status is RunStatus.SUCCEEDED
    assert result.steps["waitForReady"] == [{"ready": True}]
    assert event_port.acknowledged == 1
    assert event_port.rejected == 0
    assert event_port.acknowledgement_checkpoint_verified is True
    assert checkpoint is not None
    assert "0/event/1" in checkpoint["completedTaskPaths"]
    assert checkpoint["workflowContext"]["eventProgress"]["0"]["deliveryIds"] == ["event-1"]
    assert event_port.last_subscription_id == "run-test:0"


def test_listen_all_resumes_from_checkpoint_without_requiring_acked_events_again(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: listen-all-resume
  version: "1.0.0"
timeout: {after: PT0.05S}
do:
  - waitForBoth:
      listen:
        to:
          all:
            - with:
                type: brave.event.first
            - with:
                type: brave.event.second
        read: data
      then: end
"""
    (tmp_path / "listen-all-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("listen-all-resume")
    first_port = _MemoryEventPort(
        [
            {
                "id": "first",
                "specversion": "1.0",
                "source": "https://brave.example",
                "type": "brave.event.first",
                "data": {"order": 1},
            }
        ]
    )
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    first_result = _runner(ScriptedHarnessPort(_HARNESS, []), event_port=first_port).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert first_result.status is RunStatus.TIMED_OUT
    assert first_port.acknowledged == 1
    assert checkpoint is not None
    resume_point = ResumePoint.from_checkpoint(checkpoint)

    second_port = _MemoryEventPort(
        [
            {
                "id": "second",
                "specversion": "1.0",
                "source": "https://brave.example",
                "type": "brave.event.second",
                "data": {"order": 2},
            }
        ]
    )
    resumed_request = replace(request, resume_point=resume_point)
    second_result = _runner(ScriptedHarnessPort(_HARNESS, []), event_port=second_port).run(resumed_request)

    assert second_result.status is RunStatus.SUCCEEDED
    assert second_result.steps["waitForBoth"] == [{"order": 1}, {"order": 2}]
    assert second_port.acknowledged == 1


def test_listen_redelivery_after_checkpoint_is_acked_without_duplicate_consumption(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: listen-redelivery
  version: "1.0.0"
do:
  - waitForReady:
      listen:
        to:
          all:
            - with:
                type: brave.workflow.ready
            - with:
                type: brave.workflow.finished
        read: data
      then: end
"""
    (tmp_path / "listen-redelivery.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("listen-redelivery")
    event = {
        "id": "stable-event-42",
        "specversion": "1.0",
        "source": "https://brave.example",
        "type": "brave.workflow.ready",
        "data": {"ready": True},
    }
    finished_event = {
        "id": "stable-event-43",
        "specversion": "1.0",
        "source": "https://brave.example",
        "type": "brave.workflow.finished",
        "data": {"finished": True},
    }
    first_port = _MemoryEventPort([event, finished_event])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    first_result = _runner(ScriptedHarnessPort(_HARNESS, []), event_port=first_port).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert first_result.status is RunStatus.SUCCEEDED
    assert checkpoint is not None
    progress = checkpoint["workflowContext"]["eventProgress"]["0"]
    assert progress["deliveryIds"] == ["stable-event-42", "stable-event-43"]
    assert first_port.acknowledged == 2

    # Recreate the durable checkpoint boundary after the first filter matched,
    # before the second event was consumed or the first delivery was settled.
    checkpoint["completedTaskPaths"].remove("0")
    progress["events"] = [{"ready": True}]
    progress["matchedFilters"] = [0]
    progress["deliveryIds"] = ["stable-event-42"]
    progress["complete"] = False
    checkpoint["status"] = RunStatus.TIMED_OUT.value
    checkpoint["workflowContext"]["taskResults"].pop("0", None)
    FileCheckpointStore(tmp_path / "runs").save("run-test", checkpoint)
    resume_point = ResumePoint.from_checkpoint(checkpoint)
    replay_port = _MemoryEventPort([event, finished_event])
    resumed_request = replace(request, resume_point=resume_point)
    resumed = _runner(ScriptedHarnessPort(_HARNESS, []), event_port=replay_port).run(resumed_request)

    assert resumed.status is RunStatus.SUCCEEDED
    assert resumed.steps["waitForReady"] == [{"ready": True}, {"finished": True}]
    assert replay_port.acknowledged == 2
    assert replay_port.rejected == 0
    assert replay_port.last_subscription_id == "run-test:0"


def test_fork_runs_branches_concurrently_and_keeps_branch_scopes_isolated(tmp_path: Path) -> None:
    class BarrierHarnessPort(CapabilityPort):
        def __init__(self) -> None:
            self.barrier = threading.Barrier(2)
            self.requests: list[dict] = []
            self.lock = threading.Lock()

        def invoke(self, capability: str, arguments: dict) -> dict:
            assert capability == "agents.invoke.fake:invoke"
            with self.lock:
                self.requests.append(arguments)
            self.barrier.wait(timeout=5)
            title = arguments["prompt"].split("\n\nReply with JSON only.", 1)[0]
            return {"status": "completed", "text": json.dumps({"title": title})}

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: fork-concurrency
  version: "1.0.0"
do:
  - parallel:
      fork:
        branches:
          - first:
              call: brave://harness/invoke
              with:
                prompt: "first"
                outputSchema:
                  type: object
                  required: [title]
                  properties:
                    title:
                      type: string
          - second:
              call: brave://harness/invoke
              with:
                prompt: "second"
                outputSchema:
                  type: object
                  required: [title]
                  properties:
                    title:
                      type: string
"""
    (tmp_path / "fork-concurrency.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("fork-concurrency")
    harness = BarrierHarnessPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert {item["prompt"].split("\n\nReply with JSON only.", 1)[0] for item in harness.requests} == {
        "first",
        "second",
    }
    assert result.steps["first"]["data"]["title"] == "first"
    assert result.steps["second"]["data"]["title"] == "second"
    assert result.output == [result.steps["first"], result.steps["second"]]


def test_fork_branches_resume_from_their_own_checkpoints(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: fork-resume
  version: "1.0.0"
do:
  - parallel:
      fork:
        branches:
          - first:
              do:
                - Draft:
                    call: brave://harness/invoke
                    with:
                      prompt: "draft once"
                      outputSchema:
                        type: object
                        required: [title]
                        properties:
                          title:
                            type: string
                - Publish:
                    call: brave://harness/invoke
                    with:
                      prompt: "publish after resume"
                      outputSchema:
                        type: object
                        required: [title]
                        properties:
                          title:
                            type: string
          - second:
              set:
                branch: second
"""
    (tmp_path / "fork-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("fork-resume")

    class InterruptSecondCallHarness(ScriptedHarnessPort):
        def __init__(self) -> None:
            super().__init__(_HARNESS, [_GOOD])
            self.interrupt_next = False

        def invoke(self, capability: str, arguments: dict) -> dict:
            if self.interrupt_next:
                self.interrupt_next = False
                return outcome("cancelled")
            result = super().invoke(capability, arguments)
            self.interrupt_next = True
            return result

    first_harness = InterruptSecondCallHarness()
    first_request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    first_result = _runner(first_harness).run(first_request)

    assert first_result.status is RunStatus.CANCELLED
    assert len(first_harness.requests) == 1
    assert first_harness.requests[0]["prompt"].startswith("draft once")

    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    fork_progress = checkpoint["workflowContext"]["forkProgress"]["0"]
    assert "0/fork/0/do/0" in fork_progress["0"]["completedTaskPaths"]
    assert "0/fork/0/do/0" not in checkpoint["completedTaskPaths"]

    resume_point = ResumePoint.from_checkpoint(checkpoint)
    resumed_harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    resumed_request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    resumed_request = replace(resumed_request, resume_point=resume_point)

    resumed_result = _runner(resumed_harness).run(resumed_request)

    assert resumed_result.status is RunStatus.SUCCEEDED
    assert len(resumed_harness.requests) == 1
    assert resumed_harness.requests[0]["prompt"].startswith("publish after resume")
    final_checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert final_checkpoint is not None
    assert final_checkpoint["workflowContext"]["forkProgress"] == {}


def test_competing_fork_restores_persisted_winner(tmp_path: Path, monkeypatch) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: compete-resume
  version: "1.0.0"
do:
  - race:
      fork:
        compete: true
        branches:
          - first:
              call: brave://harness/invoke
              with:
                prompt: "first candidate"
                outputSchema:
                  type: object
                  required: [title]
                  properties:
                    title:
                      type: string
          - second:
              call: brave://harness/invoke
              with:
                prompt: "second candidate"
                outputSchema:
                  type: object
                  required: [title]
                  properties:
                    title:
                      type: string
"""
    (tmp_path / "compete-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("compete-resume")
    original_save = FileCheckpointStore.save
    interruption_lock = threading.Lock()
    interrupted = False

    def interrupt_after_winner(store: FileCheckpointStore, run_id: str, checkpoint: dict) -> None:
        nonlocal interrupted
        original_save(store, run_id, checkpoint)
        fork_state = checkpoint.get("workflowContext", {}).get("forkProgress", {}).get("0", {})
        with interruption_lock:
            should_interrupt = fork_state.get("winner") is not None and not interrupted
            if should_interrupt:
                interrupted = True
        if should_interrupt:
            raise WorkflowCancelledError("simulated interruption after winner checkpoint")

    monkeypatch.setattr(FileCheckpointStore, "save", interrupt_after_winner)
    first_harness = ScriptedHarnessPort(_HARNESS, [_GOOD, _GOOD])
    first_request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    first_result = _runner(first_harness).run(first_request)

    assert first_result.status is RunStatus.CANCELLED
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    fork_state = checkpoint["workflowContext"]["forkProgress"]["0"]
    winner = fork_state["winner"]
    assert winner in {0, 1}
    assert f"0/fork/{winner}" in fork_state[str(winner)]["completedTaskPaths"]

    resume_point = ResumePoint.from_checkpoint(checkpoint)
    resumed_harness = ScriptedHarnessPort(_HARNESS, [])
    resumed_request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    resumed_request = replace(resumed_request, resume_point=resume_point)

    resumed_result = _runner(resumed_harness).run(resumed_request)

    assert resumed_result.status is RunStatus.SUCCEEDED
    assert resumed_harness.requests == []
    final_checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert final_checkpoint is not None
    assert final_checkpoint["workflowContext"]["forkProgress"] == {}


def test_resume_applies_persisted_named_task_transition(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: named-transition
  version: "1.0.0"
do:
  - first:
      set:
        ready: true
  - skipped:
      call: brave://harness/invoke
      with:
        prompt: "must be skipped"
  - target:
      call: brave://harness/invoke
      with:
        prompt: "transition target"
      then: end
"""
    (tmp_path / "named-transition.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("named-transition")
    resume_point = ResumePoint(
        steps={},
        position=RunPosition(state_name=None, action_index=0),
        completed_task_paths=frozenset({"0"}),
        workflow_context={
            "context": {"ready": True},
            "taskResults": {"0": {"ready": True}},
            "taskTransitions": {"0": "2"},
        },
    )
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    request = replace(request, resume_point=resume_point)

    result = _runner(harness).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")

    assert result.status is RunStatus.SUCCEEDED
    assert len(harness.requests) == 1
    assert harness.requests[0]["prompt"] == "transition target"
    assert checkpoint is not None
    assert "1" not in checkpoint["completedTaskPaths"]
    assert checkpoint["workflowContext"]["taskTransitions"] == {}


def test_named_task_timeout_is_inherited_by_nested_tasks(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: nested-timeout
  version: "1.0.0"
use:
  timeouts:
    quick:
      after: PT0.01S
do:
  - bounded:
      timeout: quick
      do:
        - pause:
            wait: PT0.05S
"""
    (tmp_path / "nested-timeout.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("nested-timeout")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.TIMED_OUT
    assert "task 'pause' exceeded its timeout" in result.error_message


def test_iso_duration_is_accepted_for_wait_and_named_timeout(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: iso-duration-timeout
  version: "1.0.0"
use:
  timeouts:
    quick:
      after: PT0.001S
do:
  - bounded:
      timeout: quick
      do:
        - pause:
            wait: PT0.05S
"""
    (tmp_path / "iso-duration-timeout.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("iso-duration-timeout")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.TIMED_OUT
    assert "task 'pause' exceeded its timeout" in result.error_message


def test_iso_8601_durations_support_calendar_and_fixed_units() -> None:
    assert WorkflowTaskExecutor._duration_seconds("PT1.5S") == 1.5
    assert WorkflowTaskExecutor._duration_seconds("P1W") == 604800
    assert WorkflowTaskExecutor._duration_seconds("P2DT3H4M5S") == 183845
    assert 27 * 86400 < WorkflowTaskExecutor._duration_seconds("P1M") < 32 * 86400
    assert WorkflowTaskExecutor._duration_seconds("P0D") == 0
    assert WorkflowTaskExecutor._duration_seconds("PT0S") == 0
    assert WorkflowTaskExecutor._duration_seconds({"milliseconds": 250}) == 0.25


def test_iso_8601_duration_rejects_invalid_values() -> None:
    for value in ("P", "PT", "P-1D", "P1.2.3D", {"nanos": 1}, {"seconds": 1.5}):
        try:
            WorkflowTaskExecutor._duration_seconds(value)
        except WorkflowError:
            continue
        raise AssertionError(f"invalid duration was accepted: {value!r}")


def test_workflow_evaluate_loose_mode_applies_to_task_values(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: loose-expressions
  version: "1.0.0"
evaluate:
  language: jq
  mode: loose
do:
  - calculate:
      set:
        topicLength: ".topic | length"
"""
    (tmp_path / "loose-expressions.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("loose-expressions")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.output == {"topicLength": 5}


def test_try_catches_structured_named_error_using_static_filter(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: structured-catch
  version: "1.0.0"
use:
  errors:
    unavailable:
      type: https://open-workflow-specification.org/spec/1.0.0/errors/communication
      status: 503
      title: Service Unavailable
      detail: Service is temporarily unavailable
do:
  - guarded:
      try:
        - fail:
            raise:
              error: unavailable
      catch:
        errors:
          with:
            type: https://open-workflow-specification.org/spec/1.0.0/errors/communication
            status: 503
        as: failure
        do:
          - recover:
              set:
                recoveredStatus: "${ $failure.status }"
output:
  as: "${ $context.recoveredStatus }"
"""
    (tmp_path / "structured-catch.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("structured-catch")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.output == 503


def test_raise_task_uses_full_nested_json_pointer_instance_path(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: raise-instance-path
  version: "1.0.0"
do:
  - guarded:
      try:
        - fail:
            raise:
              error:
                type: https://open-workflow-specification.org/spec/1.0.0/errors/communication
                status: 404
                title: Missing
      catch:
        as: failure
        do:
          - recover:
              set:
                instance: "${ $failure.instance }"
output:
  as: "${ $context.instance }"
"""
    (tmp_path / "raise-instance-path.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("raise-instance-path")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.output == "/do/0/guarded/try/0/fail"


@pytest.mark.parametrize(
    ("filter_key", "expression", "expected_status"),
    [
        ("when", "${ $failure.status == 503 }", RunStatus.SUCCEEDED),
        ("when", "${ $failure.status == 404 }", RunStatus.FAILED),
        ("exceptWhen", "${ $failure.status == 503 }", RunStatus.FAILED),
        ("exceptWhen", "${ $failure.status == 404 }", RunStatus.SUCCEEDED),
    ],
)
def test_try_catch_when_and_except_when_use_problem_details_alias(
    tmp_path: Path, filter_key: str, expression: str, expected_status: RunStatus
) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: conditional-catch
  version: "1.0.0"
do:
  - guarded:
      try:
        - fail:
            raise:
              error:
                type: https://example.test/errors/unavailable
                status: 503
                title: Unavailable
      catch:
        as: failure
        FILTER_KEY: 'FILTER_EXPRESSION'
        do:
          - recover:
              set:
                recoveredStatus: "${ $failure.status }"
output:
  as: "${ $context.recoveredStatus }"
"""
    workflow = workflow.replace("FILTER_KEY", filter_key).replace("FILTER_EXPRESSION", expression)
    (tmp_path / "conditional-catch.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("conditional-catch")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is expected_status
    if expected_status is RunStatus.SUCCEEDED:
        assert result.output == 503
    else:
        assert "workflow task 'fail' raised: Unavailable" in result.error_message


def test_try_does_not_catch_errors_that_do_not_match_static_filter(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: filtered-catch
  version: "1.0.0"
do:
  - guarded:
      try:
        - fail:
            raise:
              error:
                type: https://open-workflow-specification.org/spec/1.0.0/errors/communication
                status: 503
                detail: unavailable
      catch:
        errors:
          with:
            status: 404
        do:
          - recover:
              set:
                recovered: true
"""
    (tmp_path / "filtered-catch.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("filtered-catch")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.FAILED
    assert "workflow task 'fail' raised: unavailable" in result.error_message


def test_try_retries_failed_task_and_runs_catch_after_retry_limit(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: retry-catch
  version: "1.0.0"
do:
  - guarded:
      try:
        - invoke:
            call: brave://harness/invoke
            with:
              prompt: "retry me"
      catch:
        errors:
          with:
            status: 500
        retry:
          delay: PT0S
          backoff:
            exponential: {}
          limit:
            attempt:
              count: 1
        as: failure
        do:
          - recover:
              set:
                attemptsExhausted: "${ $failure.status }"
output:
  as: "${ $context.attemptsExhausted }"
"""
    (tmp_path / "retry-catch.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("retry-catch")
    harness = ScriptedHarnessPort(
        _HARNESS,
        [
            outcome("failed", error_message="temporary failure"),
            outcome("failed", error_message="still unavailable"),
        ],
    )
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.output == 500
    assert len(harness.requests) == 2


def test_try_resolves_reusable_retry_policy_and_evaluates_retry_condition(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: reusable-retry
  version: "1.0.0"
use:
  retries:
    retryOnce:
      when: "${ $failure.status == 500 }"
      delay: PT0S
      backoff:
        linear: {}
      limit:
        attempt:
          count: 1
do:
  - guarded:
      try:
        - invoke:
            call: brave://harness/invoke
            with:
              prompt: "retry me"
      catch:
        errors:
          with:
            status: 500
        as: failure
        retry: retryOnce
"""
    (tmp_path / "reusable-retry.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("reusable-retry")
    harness = ScriptedHarnessPort(
        _HARNESS,
        [
            outcome("failed", error_message="temporary failure"),
            outcome("completed", text="recovered"),
        ],
    )
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert len(harness.requests) == 2


def test_retry_wait_resumes_before_reinvoking_failed_task(tmp_path: Path, monkeypatch) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: retry-resume
  version: "1.0.0"
do:
  - guarded:
      try:
        - invoke:
            call: brave://harness/invoke
            with:
              prompt: "retry after restart"
      catch:
        errors:
          with:
            status: 500
        retry:
          delay: PT0.2S
          limit:
            attempt:
              count: 1
        as: failure
"""
    (tmp_path / "retry-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("retry-resume")
    resumed_sleeps: list[float] = []

    class RetryClock:
        def __init__(self) -> None:
            self.current = time.time()

        def time(self) -> float:
            return self.current

        def sleep(self, seconds: float) -> None:
            resumed_sleeps.append(seconds)
            self.current += seconds

    retry_clock = RetryClock()
    monkeypatch.setattr(
        task_tree_executor_module,
        "time",
        SimpleNamespace(time=retry_clock.time, sleep=retry_clock.sleep, monotonic=time.monotonic),
    )
    first_harness = ScriptedHarnessPort(_HARNESS, [outcome("failed", error_message="temporary failure")])
    original_save = FileCheckpointStore.save
    interrupted = False

    def interrupt_after_retry_deadline(store, run_id, checkpoint):
        nonlocal interrupted
        original_save(store, run_id, checkpoint)
        state = checkpoint.get("workflowContext", {}).get("retryProgress", {}).get("0", {})
        if state.get("nextRetryAt") is not None and not interrupted:
            interrupted = True
            raise WorkflowCancelledError("simulated restart after retry checkpoint")

    monkeypatch.setattr(FileCheckpointStore, "save", interrupt_after_retry_deadline)
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    first_result = _runner(first_harness).run(request)

    assert first_result.status is RunStatus.CANCELLED
    assert interrupted
    assert len(first_harness.requests) == 1

    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    assert "0" not in checkpoint["completedTaskPaths"]
    deadline = checkpoint["workflowContext"]["retryProgress"]["0"]["nextRetryAt"]
    assert isinstance(deadline, (int, float))

    resumed_request = replace(request, resume_point=ResumePoint.from_checkpoint(checkpoint))
    resumed_harness = ScriptedHarnessPort(_HARNESS, [outcome("completed", text="recovered")])
    assert retry_clock.current < float(deadline)
    resumed_result = _runner(resumed_harness).run(resumed_request)

    assert resumed_result.status is RunStatus.SUCCEEDED
    assert len(resumed_harness.requests) == 1
    assert sum(resumed_sleeps) > 0.1
    final_checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert final_checkpoint is not None
    assert final_checkpoint["workflowContext"]["retryProgress"] == {}
    assert "0" in final_checkpoint["completedTaskPaths"]


@pytest.mark.parametrize(
    ("backoff", "expected"),
    [
        ({"constant": {}}, 13.0),
        ({"linear": {}}, 23.0),
        ({"exponential": {}}, 23.0),
    ],
)
def test_retry_delay_applies_configured_backoff_and_jitter(backoff, expected, monkeypatch) -> None:
    from brave_workflows.workflow import brave_workflows_task_tree_executor as executor_module
    from brave_workflows.workflow.brave_workflows_task_tree_executor import WorkflowTaskExecutor

    monkeypatch.setattr(executor_module.random, "uniform", lambda lower, upper: 3.0)
    executor = object.__new__(WorkflowTaskExecutor)

    delay = executor._retry_delay(
        {
            "delay": {"seconds": 10},
            "backoff": backoff,
            "jitter": {"from": {"seconds": 1}, "to": {"seconds": 5}},
        },
        2,
    )

    assert delay == expected


def test_retry_delay_rejects_inverted_jitter_range() -> None:
    from brave_workflows.workflow.brave_workflows_task_tree_executor import WorkflowTaskExecutor
    from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="jitter.from must not exceed jitter.to"):
        executor._retry_delay(
            {
                "delay": {"seconds": 1},
                "jitter": {"from": {"seconds": 5}, "to": {"seconds": 2}},
            },
            1,
        )


def test_retry_delay_rejects_multiple_backoff_strategies() -> None:
    from brave_workflows.workflow.brave_workflows_task_tree_executor import WorkflowTaskExecutor
    from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="backoff must select exactly one strategy"):
        executor._retry_delay(
            {
                "delay": {"seconds": 1},
                "backoff": {"constant": {}, "linear": {}},
            },
            1,
        )


@pytest.mark.parametrize(
    ("limit", "retry_count", "elapsed", "expected"),
    [
        ({"attempt": {"count": 0}}, 0, 0.0, False),
        ({"attempt": {"count": 1}}, 0, 0.0, True),
        ({"attempt": {"count": 1}}, 1, 0.0, False),
        ({"duration": "PT5S"}, 0, 4.9, True),
        ({"duration": "PT5S"}, 0, 5.0, False),
        ({"duration": "PT5S"}, 0, 6.0, False),
    ],
)
def test_retry_allowed_enforces_attempt_and_elapsed_duration_limits(
    limit, retry_count, elapsed, expected, monkeypatch
) -> None:
    from brave_workflows.workflow import brave_workflows_task_tree_executor as executor_module
    from brave_workflows.workflow.brave_workflows_task_tree_executor import WorkflowTaskExecutor

    monkeypatch.setattr(executor_module.time, "time", lambda: 100.0 + elapsed)
    executor = object.__new__(WorkflowTaskExecutor)

    allowed = executor._retry_allowed(
        {"limit": limit},
        {},
        "failure",
        retry_count,
        100.0,
    )

    assert allowed is expected


def test_restored_problem_details_preserve_timeout_error_type() -> None:
    error = WorkflowTaskExecutor._restore_problem_details(
        {
            "type": WorkflowTimeoutError.error_type,
            "status": 408,
            "title": "Workflow Timeout",
            "detail": "persisted task timeout",
        },
        "test checkpoint",
    )

    assert isinstance(error, WorkflowTimeoutError)
    assert error.status == 408
    assert error.detail == "persisted task timeout"


@pytest.mark.parametrize(
    "problem",
    [
        {"status": 500, "detail": "missing type"},
        {"type": "about:blank", "detail": "missing status"},
        {"type": "", "status": 500, "detail": "empty type"},
        {"type": "about:blank", "status": True, "detail": "boolean status"},
        {"type": "about:blank", "status": 99, "detail": "status below HTTP range"},
        {"type": "about:blank", "status": 600, "detail": "status above HTTP range"},
    ],
)
def test_restored_problem_details_reject_incomplete_or_invalid_required_fields(problem: dict) -> None:
    from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

    with pytest.raises(WorkflowError, match="invalid Problem Details fields"):
        WorkflowTaskExecutor._restore_problem_details(problem, "test checkpoint")


def test_retry_allowed_rejects_invalid_attempt_count() -> None:
    from brave_workflows.workflow.brave_workflows_task_tree_executor import WorkflowTaskExecutor
    from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

    executor = object.__new__(WorkflowTaskExecutor)

    with pytest.raises(WorkflowError, match="attempt.count must be a non-negative integer"):
        executor._retry_allowed(
            {"limit": {"attempt": {"count": True}}},
            {},
            "failure",
            0,
            100.0,
        )


def test_retry_attempt_duration_times_out_attempt_and_allows_retry(tmp_path: Path, monkeypatch) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: retry-attempt-timeout
  version: "1.0.0"
do:
  - guarded:
      timeout:
        after: PT10S
      try:
        - invoke:
            call: brave://harness/invoke
            with:
              prompt: "bounded attempt"
      catch:
        retry:
          delay: PT0S
          limit:
            attempt:
              count: 1
              duration: PT1S
        as: failure
        do:
          - recover:
              set:
                recovered: true
output:
  as: "${ $context.recovered }"
"""
    (tmp_path / "retry-attempt-timeout.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("retry-attempt-timeout")
    clock = SimpleNamespace(current=100.0)
    monkeypatch.setattr(task_tree_executor_module.time, "monotonic", lambda: clock.current)

    class AdvancingHarness(ScriptedHarnessPort):
        def invoke(self, capability, arguments):
            result = super().invoke(capability, arguments)
            if len(self.requests) == 2:
                clock.current += 2.0
            return result

    harness = AdvancingHarness(
        _HARNESS,
        [
            outcome("failed", error_message="initial failure"),
            outcome("completed", text="retry exceeded its deadline"),
        ],
    )
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.output is True
    assert len(harness.requests) == 2


def test_competing_fork_ignores_failed_branch_when_another_branch_succeeds(tmp_path: Path) -> None:
    class MixedOutcomeHarness(CapabilityPort):
        def __init__(self) -> None:
            self.barrier = threading.Barrier(2)

        def invoke(self, capability: str, arguments: dict) -> dict:
            self.barrier.wait(timeout=5)
            if arguments["prompt"] == "unavailable candidate":
                return outcome("failed", error_message="candidate unavailable")
            return outcome("completed", text='{"title": "winner"}')

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: compete-with-failure
  version: "1.0.0"
do:
  - race:
      fork:
        compete: true
        branches:
          - unavailable:
              call: brave://harness/invoke
              with:
                prompt: "unavailable candidate"
                outputSchema:
                  type: object
                  required: [title]
                  properties:
                    title:
                      type: string
          - available:
              call: brave://harness/invoke
              with:
                prompt: "available candidate"
                outputSchema:
                  type: object
                  required: [title]
                  properties:
                    title:
                      type: string
"""
    (tmp_path / "compete-with-failure.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("compete-with-failure")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(MixedOutcomeHarness()).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert result.steps["available"]["data"]["title"] == "winner"


def test_competing_fork_fails_when_every_branch_fails(tmp_path: Path) -> None:
    class FailingHarness(CapabilityPort):
        def invoke(self, capability: str, arguments: dict) -> dict:
            return outcome("failed", error_message=f"{arguments['prompt']} failed")

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: compete-all-fail
  version: "1.0.0"
do:
  - race:
      fork:
        compete: true
        branches:
          - first:
              call: brave://harness/invoke
              with:
                prompt: "first"
          - second:
              call: brave://harness/invoke
              with:
                prompt: "second"
"""
    (tmp_path / "compete-all-fail.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("compete-all-fail")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(FailingHarness()).run(request)

    assert result.status is RunStatus.FAILED
    assert "all branches of fork task 'race' failed" in result.error_message
    assert "first failed" in result.error_message
    assert "second failed" in result.error_message


def test_competing_fork_reports_root_failure_instead_of_cancellation(tmp_path: Path) -> None:
    class FailureAndCancellationHarness(CapabilityPort):
        def __init__(self) -> None:
            self.barrier = threading.Barrier(2)

        def invoke(self, capability: str, arguments: dict) -> dict:
            self.barrier.wait(timeout=5)
            if arguments["prompt"] == "primary failure":
                return outcome("failed", error_message="primary candidate failed")
            return outcome("cancelled")

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: compete-failure-cause
  version: "1.0.0"
do:
  - race:
      fork:
        compete: true
        branches:
          - failing:
              call: brave://harness/invoke
              with:
                prompt: "primary failure"
          - interrupted:
              call: brave://harness/invoke
              with:
                prompt: "sibling cancellation"
"""
    (tmp_path / "compete-failure-cause.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("compete-failure-cause")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(FailureAndCancellationHarness()).run(request)

    assert result.status is RunStatus.FAILED
    assert "primary candidate failed" in result.error_message
    assert "cancelled" not in result.error_message
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    branch_progress = checkpoint["workflowContext"]["forkProgress"]["0"]
    assert branch_progress["0"]["status"] == "failed"
    assert "primary candidate failed" in branch_progress["0"]["error"]["detail"]
    assert branch_progress["1"]["status"] == "cancelled"


def test_fork_preserves_single_branch_problem_details_error(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: fork-preserve-error
  version: "1.0.0"
do:
  - parallel:
      fork:
        branches:
          - failing:
              do:
                - fail:
                    raise:
                      error:
                        type: https://example.test/errors/unavailable
                        status: 503
                        title: Service Unavailable
                        detail: upstream service is unavailable
"""
    (tmp_path / "fork-preserve-error.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("fork-preserve-error")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.FAILED
    assert result.error_message == "workflow task 'fail' raised: upstream service is unavailable"
    assert "fork task 'parallel' failed" not in result.error_message


def test_fork_reports_branch_failure_instead_of_sibling_cancellation(tmp_path: Path) -> None:
    class FailureAndCancellationHarness(CapabilityPort):
        def __init__(self) -> None:
            self.barrier = threading.Barrier(2)

        def invoke(self, capability: str, arguments: dict) -> dict:
            self.barrier.wait(timeout=5)
            if arguments["prompt"] == "primary failure":
                return outcome("failed", error_message="primary branch failed")
            return outcome("cancelled")

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: fork-failure-cause
  version: "1.0.0"
do:
  - parallel:
      fork:
        branches:
          - failing:
              call: brave://harness/invoke
              with:
                prompt: "primary failure"
          - interrupted:
              call: brave://harness/invoke
              with:
                prompt: "sibling cancellation"
"""
    (tmp_path / "fork-failure-cause.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("fork-failure-cause")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(FailureAndCancellationHarness()).run(request)

    assert result.status is RunStatus.FAILED
    assert "primary branch failed" in result.error_message
    assert "cancelled" not in result.error_message
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    branch_progress = checkpoint["workflowContext"]["forkProgress"]["0"]
    assert branch_progress["0"]["status"] == "failed"
    assert "primary branch failed" in branch_progress["0"]["error"]["detail"]
    assert branch_progress["1"]["status"] == "cancelled"


def test_retry_duration_expiry_during_restart_runs_catch_without_another_attempt(
    tmp_path: Path, monkeypatch
) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: retry-duration-resume
  version: "1.0.0"
do:
  - guarded:
      try:
        - invoke:
            call: brave://harness/invoke
            with:
              prompt: "retry must expire during downtime"
      catch:
        retry:
          delay: PT0.2S
          limit:
            duration: PT1S
            attempt:
              count: 3
        as: failure
        do:
          - recover:
              set:
                expiredStatus: "${ $failure.status }"
output:
  as: "${ $context.expiredStatus }"
"""
    (tmp_path / "retry-duration-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("retry-duration-resume")

    class RetryClock:
        def __init__(self) -> None:
            self.current = time.time()

        def time(self) -> float:
            return self.current

        def sleep(self, seconds: float) -> None:
            self.current += seconds

    retry_clock = RetryClock()
    monkeypatch.setattr(
        task_tree_executor_module,
        "time",
        SimpleNamespace(time=retry_clock.time, sleep=retry_clock.sleep, monotonic=time.monotonic),
    )
    first_harness = ScriptedHarnessPort(
        _HARNESS, [outcome("failed", error_message="initial temporary failure")]
    )
    original_save = FileCheckpointStore.save
    interrupted = False

    def interrupt_after_retry_deadline(store, run_id, checkpoint):
        nonlocal interrupted
        original_save(store, run_id, checkpoint)
        state = checkpoint.get("workflowContext", {}).get("retryProgress", {}).get("0", {})
        if state.get("nextRetryAt") is not None and not interrupted:
            interrupted = True
            raise WorkflowCancelledError("simulated restart during retry delay")

    monkeypatch.setattr(FileCheckpointStore, "save", interrupt_after_retry_deadline)
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    first_result = _runner(first_harness).run(request)
    assert first_result.status is RunStatus.CANCELLED
    assert interrupted
    assert len(first_harness.requests) == 1
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    assert checkpoint["workflowContext"]["retryProgress"]["0"]["lastError"]["detail"].endswith(
        "initial temporary failure"
    )
    for invalid_state in ("retryCount", "startedAt", "nextRetryAt", "lastError"):
        malformed = json.loads(json.dumps(checkpoint))
        retry_state = malformed["workflowContext"]["retryProgress"]["0"]
        if invalid_state == "retryCount":
            retry_state[invalid_state] = True
        elif invalid_state in {"startedAt", "nextRetryAt"}:
            retry_state[invalid_state] = float("inf")
        else:
            retry_state[invalid_state] = {"status": 500, "detail": "missing required type"}
        malformed_request = replace(request, resume_point=ResumePoint.from_checkpoint(malformed))
        malformed_result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(malformed_request)
        assert malformed_result.status is RunStatus.FAILED
        assert "restored retry" in malformed_result.error_message
    retry_clock.current += 2.0
    resumed_request = replace(request, resume_point=ResumePoint.from_checkpoint(checkpoint))
    resumed_harness = ScriptedHarnessPort(_HARNESS, [])
    resumed_result = _runner(resumed_harness).run(resumed_request)
    assert resumed_result.status is RunStatus.SUCCEEDED
    assert resumed_result.output == 500
    assert resumed_harness.requests == []


def test_failed_fork_branch_is_not_replayed_after_resume(
    tmp_path: Path,
) -> None:
    class CountingFailureHarness(CapabilityPort):
        def __init__(self) -> None:
            self.calls = 0

        def invoke(self, capability: str, arguments: dict) -> dict:
            self.calls += 1
            return outcome("failed", error_message="side effect completed before failure")

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: failed-fork-resume
  version: "1.0.0"
do:
  - parallel:
      fork:
        branches:
          - failedBranch:
              call: brave://harness/invoke
              with:
                prompt: "perform operation then fail"
"""
    (tmp_path / "failed-fork-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("failed-fork-resume")
    harness = CountingFailureHarness()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    first_result = _runner(harness).run(request)

    assert first_result.status is RunStatus.FAILED
    assert harness.calls == 1
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    branch = checkpoint["workflowContext"]["forkProgress"]["0"]["0"]
    assert branch["status"] == "failed"

    resumed_request = replace(request, resume_point=ResumePoint.from_checkpoint(checkpoint))
    resumed_result = _runner(harness).run(resumed_request)

    assert resumed_result.status is RunStatus.FAILED
    assert "side effect completed before failure" in resumed_result.error_message
    assert harness.calls == 1


def test_competing_fork_rejects_non_resumable_persisted_winner(tmp_path: Path, monkeypatch) -> None:
    class CountingHarness(CapabilityPort):
        def __init__(self) -> None:
            self.calls = 0

        def invoke(self, capability: str, arguments: dict) -> dict:
            self.calls += 1
            return outcome("completed", text='{"winner": true}')

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: invalid-winner-resume
  version: "1.0.0"
do:
  - race:
      fork:
        compete: true
        branches:
          - candidate:
              call: brave://harness/invoke
              with:
                prompt: "select winner"
"""
    (tmp_path / "invalid-winner-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("invalid-winner-resume")
    harness = CountingHarness()
    original_save = FileCheckpointStore.save
    interrupted = False

    def interrupt_after_winner(store: FileCheckpointStore, run_id: str, checkpoint: dict) -> None:
        nonlocal interrupted
        original_save(store, run_id, checkpoint)
        fork_state = checkpoint.get("workflowContext", {}).get("forkProgress", {}).get("0", {})
        if fork_state.get("winner") is not None and not interrupted:
            interrupted = True
            raise WorkflowCancelledError("simulated interruption after winner checkpoint")

    monkeypatch.setattr(FileCheckpointStore, "save", interrupt_after_winner)
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    first_result = _runner(harness).run(request)

    assert first_result.status is RunStatus.CANCELLED
    assert interrupted
    assert harness.calls == 1
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    restored = json.loads(json.dumps(checkpoint))
    fork_state = restored["workflowContext"]["forkProgress"]["0"]
    winner = fork_state["winner"]
    fork_state[str(winner)]["status"] = "failed"
    fork_state[str(winner)]["error"] = {
        "type": "about:blank",
        "title": "Persisted branch failure",
        "status": 500,
        "detail": "winner branch cannot be resumed",
    }

    resumed_request = replace(request, resume_point=ResumePoint.from_checkpoint(restored))
    resumed_result = _runner(harness).run(resumed_request)

    assert resumed_result.status is RunStatus.FAILED
    assert "persisted winner branch is not resumable" in resumed_result.error_message
    assert harness.calls == 1

    # Corrupt checkpoint collections must fail as a workflow error, not leak a
    # Python TypeError from membership testing during resume.
    malformed = json.loads(json.dumps(checkpoint))
    malformed_fork = malformed["workflowContext"]["forkProgress"]["0"]
    malformed_winner = malformed_fork["winner"]
    malformed_fork[str(malformed_winner)]["status"] = "cancelled"
    malformed_fork[str(malformed_winner)]["completedTaskPaths"] = None
    malformed_request = replace(request, resume_point=ResumePoint.from_checkpoint(malformed))
    malformed_result = _runner(harness).run(malformed_request)

    assert malformed_result.status is RunStatus.FAILED
    assert "persisted winner has invalid completed paths" in malformed_result.error_message
    assert harness.calls == 1


@pytest.mark.parametrize("status", [0, 99, 600])
def test_raise_task_rejects_non_http_problem_status(tmp_path: Path, status: int) -> None:
    workflow = f"""document:
  dsl: "1.0.0"
  namespace: brave
  name: invalid-raised-status
  version: "1.0.0"
do:
  - fail:
      raise:
        error:
          type: https://example.com/errors/invalid
          status: {status}
"""
    (tmp_path / "invalid-raised-status.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("invalid-raised-status")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.FAILED
    assert "status must be an HTTP status" in result.error_message


def test_raise_task_rejects_runtime_instance_that_is_not_json_pointer(tmp_path: Path) -> None:
    workflow = r"""document:
  dsl: "1.0.0"
  namespace: brave
  name: invalid-raised-instance
  version: "1.0.0"
do:
  - fail:
      raise:
        error:
          type: https://example.com/errors/invalid
          status: 400
          instance: '${ "not-a-pointer" }'
"""
    (tmp_path / "invalid-raised-instance.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("invalid-raised-instance")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.FAILED
    assert "instance must be a JSON Pointer" in result.error_message


def test_workflow_timeout_is_enforced_for_nested_task_execution(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: workflow-timeout
  version: "1.0.0"
timeout:
  after:
    milliseconds: 1
do:
  - Pause:
      wait: PT0.025S
  - Never:
      set:
        completed: true
"""
    (tmp_path / "workflow-timeout.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("workflow-timeout")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.TIMED_OUT
    assert "timeout" in (result.error_message or "").lower()


def test_workflow_deadline_is_included_in_task_checkpoints() -> None:
    scope = {
        "inputs": {},
        "input": {},
        "steps": {},
        "context": {},
        "task": {},
        "taskResults": {},
        "taskTransitions": {},
        "eventProgress": {},
        "waitProgress": {},
        "forkProgress": {},
        "runProgress": {},
        "retryProgress": {},
        "workflowDeadlineAt": 1234.5,
    }

    snapshot = WorkflowTaskExecutor._snapshot_scope(scope)

    assert snapshot["workflowDeadlineAt"] == 1234.5


def test_async_run_checkpoint_rejects_completed_state_without_result(tmp_path: Path) -> None:
    class RecordingRunPort(RunPort):
        def __init__(self) -> None:
            self.started: list[str] = []
            self.lookups: list[str] = []
            self.cleaned: list[set[str]] = []

        def execute(self, configuration: dict) -> ProcessResult:
            raise AssertionError("await:false must use start")

        def start(self, configuration: dict, idempotency_key: str) -> ProcessHandle:
            self.started.append(idempotency_key)
            return ProcessHandle("process-1")

        def get_result(self, process_id: str) -> ProcessResult | None:
            self.lookups.append(process_id)
            return None

        def set_expiry(self, process_id: str, expires_at: str) -> None:
            return None

        def cleanup_orphans(self, run_id: str, active_idempotency_keys: set[str]) -> None:
            self.cleaned.append(set(active_idempotency_keys))

        def cancel_run(self, run_id: str, reason: str) -> None:
            return None

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: async-run-checkpoint
  version: "1.0.0"
do:
  - Background:
      run:
        await: false
        shell:
          command: "echo managed-by-host"
"""
    (tmp_path / "async-run-checkpoint.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("async-run-checkpoint")
    port = RecordingRunPort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    first_result = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(request)

    assert first_result.status is RunStatus.SUCCEEDED
    assert port.started == ["run-test:0"]
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None
    progress = checkpoint["workflowContext"]["runProgress"]["0"]
    assert progress["status"] == "running"
    assert progress["processId"] == "process-1"

    malformed = json.loads(json.dumps(checkpoint))
    malformed_progress = malformed["workflowContext"]["runProgress"]["0"]
    malformed_progress["status"] = "completed"
    malformed_progress.pop("result", None)
    resumed_request = replace(request, resume_point=ResumePoint.from_checkpoint(malformed))

    resumed_result = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(resumed_request)

    assert resumed_result.status is RunStatus.FAILED
    assert "restored completed run task '0' has an invalid result" in resumed_result.error_message
    assert port.lookups == []
    # The invalid checkpoint must be rejected before host cleanup can terminate
    # processes using an untrusted/incomplete ownership set.
    assert port.cleaned == [set()]


@pytest.mark.parametrize("return_type", ["invalid", "", 1, None])
def test_run_rejects_invalid_return_type_at_schema_boundary(tmp_path: Path, return_type: object) -> None:
    workflow = f"""document:
  dsl: "1.0.0"
  namespace: brave
  name: invalid-run-return
  version: "1.0.0"
do:
  - Process:
      run:
        return: {json.dumps(return_type)}
        shell:
          command: "echo must-not-run"
"""
    (tmp_path / "invalid-run-return.yaml").write_text(workflow, encoding="utf-8")

    with pytest.raises(ValueError, match="does not conform to Serverless Workflow 1.0.0"):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)


def test_run_rejects_malformed_process_result(tmp_path: Path) -> None:
    class MalformedRunPort(RunPort):
        def execute(self, configuration: dict) -> ProcessResult:
            return ProcessResult(stdout=42, stderr="", code=0)  # type: ignore[arg-type]

        def start(self, configuration: dict, idempotency_key: str) -> ProcessHandle:
            raise AssertionError("awaited run must use execute")

        def get_result(self, process_id: str) -> ProcessResult | None:
            return None

        def set_expiry(self, process_id: str, expires_at: str) -> None:
            return None

        def cleanup_orphans(self, run_id: str, active_idempotency_keys: set[str]) -> None:
            return None

        def cancel_run(self, run_id: str, reason: str) -> None:
            return None

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: malformed-run-result
  version: "1.0.0"
do:
  - Process:
      run:
        shell:
          command: "echo malformed"
"""
    (tmp_path / "malformed-run-result.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("malformed-run-result")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=MalformedRunPort()).run(request)

    assert result.status is RunStatus.FAILED
    assert "string stdout/stderr and integer code" in result.error_message


def test_task_deadline_is_persisted_and_restored_without_resetting(monkeypatch) -> None:
    from brave_workflows.workflow import brave_workflows_task_tree_executor as executor_module

    clock = {"wall": 1000.0, "monotonic": 50.0}
    monkeypatch.setattr(executor_module.time, "time", lambda: clock["wall"])
    monkeypatch.setattr(executor_module.time, "monotonic", lambda: clock["monotonic"])
    checkpoints = []
    executor = object.__new__(WorkflowTaskExecutor)
    executor._on_checkpoint = lambda path, snapshot: checkpoints.append((path, snapshot))
    initial_scope = {
        "_deadline": None,
        "timeouts": {},
        "taskDeadlineAt": {},
        "inputs": {},
        "input": {},
        "steps": {},
        "context": {},
        "task": {},
        "taskResults": {},
        "taskTransitions": {},
    }

    first_deadline = executor._task_deadline(
        "bounded", {"timeout": {"after": {"seconds": 30}}}, initial_scope, "0"
    )

    assert first_deadline == 80.0
    assert initial_scope["taskDeadlineAt"] == {"0": 1030.0}
    assert checkpoints[-1][0] == "0/timeout/deadline"
    assert checkpoints[-1][1]["taskDeadlineAt"] == {"0": 1030.0}

    clock["wall"] += 20.0
    clock["monotonic"] += 20.0
    restored_scope = {"_deadline": None, "timeouts": {}, "taskDeadlineAt": {"0": 1030.0}}
    restored_deadline = executor._task_deadline(
        "bounded", {"timeout": {"after": {"seconds": 30}}}, restored_scope, "0"
    )

    assert restored_deadline == 80.0
    assert restored_scope["taskDeadlineAt"] == {"0": 1030.0}
    assert len(checkpoints) == 1


def test_task_deadline_restore_rejects_invalid_checkpoint_values() -> None:
    executor = object.__new__(WorkflowTaskExecutor)
    executor._on_checkpoint = lambda _path, _snapshot: None

    for invalid in (True, float("nan"), float("inf"), "2030-01-01T00:00:00Z"):
        scope = {"_deadline": None, "timeouts": {}, "taskDeadlineAt": {"0": invalid}}
        try:
            executor._task_deadline("bounded", {"timeout": {"after": "PT1M"}}, scope, "0")
        except WorkflowError as error:
            assert "deadline is invalid" in str(error)
        else:
            raise AssertionError(f"invalid restored deadline was accepted: {invalid!r}")


def test_forward_named_transition_skips_intermediate_tasks(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: forward-transition
  version: "1.0.0"
do:
  - first:
      set:
        ready: true
      then: target
  - skipped:
      call: brave://harness/invoke
      with:
        prompt: "must not execute"
  - target:
      call: brave://harness/invoke
      with:
        prompt: "forward target"
      then: end
"""
    (tmp_path / "forward-transition.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("forward-transition")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")

    assert result.status is RunStatus.SUCCEEDED
    assert [call["prompt"] for call in harness.requests] == ["forward target"]
    assert checkpoint is not None
    assert {"0", "2"}.issubset(checkpoint["completedTaskPaths"])
    assert "1" not in checkpoint["completedTaskPaths"]


def test_forward_named_transition_is_scoped_to_nested_do_list(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: nested-forward-transition
  version: "1.0.0"
do:
  - parent:
      do:
        - first:
            set:
              ready: true
            then: target
        - skipped:
            call: brave://harness/invoke
            with:
              prompt: "must not execute"
        - target:
            call: brave://harness/invoke
            with:
              prompt: "nested forward target"
      then: end
"""
    (tmp_path / "nested-forward-transition.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("nested-forward-transition")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(harness).run(request)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")

    assert result.status is RunStatus.SUCCEEDED
    assert [call["prompt"] for call in harness.requests] == ["nested forward target"]
    assert checkpoint is not None
    assert "0/do/0" in checkpoint["completedTaskPaths"]
    assert "0/do/2" in checkpoint["completedTaskPaths"]
    assert "0/do/1" not in checkpoint["completedTaskPaths"]


def test_for_task_exposes_item_and_index_as_expression_variables(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: loop-expression-variables
  version: "1.0.0"
do:
  - eachItem:
      for:
        each: item
        at: index
        in: "${ .items }"
      do:
        - process:
            call: brave://harness/invoke
            with:
              prompt: "${ $item }-${ $index }"
              outputSchema:
                type: object
                required: [title]
                properties:
                  title:
                    type: string
"""
    (tmp_path / "loop-expression-variables.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("loop-expression-variables")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD, _GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    request = replace(request, inputs={"items": ["first", "second"]})

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert [
        item["prompt"].startswith(expected)
        for item, expected in zip(harness.requests, ("first-0", "second-1"), strict=True)
    ] == [True, True]


@pytest.mark.parametrize(("should_run", "expected_calls"), [(True, 1), (False, 0)])
def test_task_input_mapping_precedes_task_if_evaluation(
    tmp_path: Path, should_run: bool, expected_calls: int
) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: mapped-input-condition
  version: "1.0.0"
do:
  - conditional:
      input:
        from: "${ { enabled: .shouldRun } }"
      if: "${ .enabled }"
      call: brave://harness/invoke
      with:
        prompt: "mapped input enabled"
        outputSchema:
          type: object
          required: [title]
          properties:
            title:
              type: string
      then: end
"""
    (tmp_path / "mapped-input-condition.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("mapped-input-condition")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD] if should_run else [])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    request = replace(request, inputs={"shouldRun": should_run})

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert len(harness.requests) == expected_calls


@pytest.mark.parametrize(
    ("each_name", "index_name", "message"),
    [
        ("input", "index", "conflicts with a reserved expression variable"),
        ("item", "task", "conflicts with a reserved expression variable"),
        ("not-valid", "index", "not a valid jq variable name"),
        ("item", "not-valid", "not a valid jq variable name"),
        ("same", "same", "must use distinct variable names"),
    ],
)
def test_for_task_rejects_invalid_iteration_variable_names(
    tmp_path: Path, each_name: str, index_name: str, message: str
) -> None:
    workflow = f"""document:
  dsl: "1.0.0"
  namespace: brave
  name: invalid-loop-variable
  version: "1.0.0"
do:
  - eachItem:
      for:
        each: {json.dumps(each_name)}
        at: {json.dumps(index_name)}
        in: "${[1]}"
      do:
        - process:
            set:
              seen: true
"""
    (tmp_path / "invalid-loop-variable.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("invalid-loop-variable")
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    result = _runner(ScriptedHarnessPort(_HARNESS, [])).run(request)

    assert result.status is RunStatus.FAILED
    assert message in (result.error_message or "")


def test_for_task_evaluates_while_against_each_item_before_running_iteration(
    tmp_path: Path,
) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: loop-while-condition
  version: "1.0.0"
do:
  - processEligibleItems:
      for:
        each: item
        at: index
        in: "${ .items }"
      while: "${ $item < 3 }"
      do:
        - process:
            call: brave://harness/invoke
            with:
              prompt: "${ $item }-${ $index }"
              outputSchema:
                type: object
                required: [title]
                properties:
                  title:
                    type: string
"""
    (tmp_path / "loop-while-condition.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("loop-while-condition")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD, _GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    request = replace(request, inputs={"items": [1, 2, 3, 4]})

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert [item["prompt"].split("\n\nReply with JSON only.", 1)[0] for item in harness.requests] == [
        "1-0",
        "2-1",
    ]


def test_for_task_output_and_export_preserve_ordered_iteration_results(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: loop-output-export
  version: "1.0.0"
do:
  - collect:
      for:
        each: item
        at: index
        in: "${ .items }"
      do:
        - capture:
            set:
              value: "${ $item * 10 }"
      output:
        schema:
          document:
            type: array
            items:
              type: object
              required: [value]
              properties:
                value:
                  type: integer
      export:
        as: "${ { collected: . } }"
        schema:
          document:
            type: object
            required: [collected]
            properties:
              collected:
                type: array
  - inspect:
      call: brave://harness/invoke
      with:
        prompt: "${ $context.collected[1].value | tostring }"
        outputSchema:
          type: object
          required: [title]
          properties:
            title:
              type: string
"""
    (tmp_path / "loop-output-export.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("loop-output-export")
    harness = ScriptedHarnessPort(_HARNESS, [_GOOD])
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())
    request = replace(request, inputs={"items": [1, 2, 3]})

    result = _runner(harness).run(request)

    assert result.status is RunStatus.SUCCEEDED
    assert harness.requests[0]["prompt"].startswith("20")


def test_for_task_resume_skips_completed_iteration_side_effects(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: loop-resume
  version: "1.0.0"
do:
  - process:
      for:
        each: item
        at: index
        in: "${ .items }"
      do:
        - invoke:
            call: brave://harness/invoke
            with:
              prompt: "${ $item | tostring }"
              outputSchema:
                type: object
                required: [title]
                properties:
                  title:
                    type: string
"""
    (tmp_path / "loop-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("loop-resume")
    token = CancelToken()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), token)
    request = replace(request, inputs={"items": [1, 2, 3]})
    backing_store = request.checkpoint_store

    class CancelAfterFirstIterationCheckpoint:
        def save(self, run_id, checkpoint):
            backing_store.save(run_id, checkpoint)
            if "0/i0/do/0" in checkpoint.get("completedTaskPaths", []):
                token.cancel()

        def load(self, run_id):
            return backing_store.load(run_id)

    request = replace(request, checkpoint_store=CancelAfterFirstIterationCheckpoint())
    first_harness = ScriptedHarnessPort(_HARNESS, [_GOOD])

    interrupted = _runner(first_harness).run(request)

    assert interrupted.status is RunStatus.CANCELLED
    assert len(first_harness.requests) == 1
    assert first_harness.requests[0]["prompt"].startswith("1")
    checkpoint = backing_store.load(request.run_id)
    assert checkpoint is not None
    assert "0/i0/do/0" in checkpoint["completedTaskPaths"]

    resume_harness = ScriptedHarnessPort(_HARNESS, [_GOOD, _GOOD])
    resumed_request = replace(
        request,
        cancel_token=CancelToken(),
        resume_point=ResumePoint.from_checkpoint(checkpoint),
    )

    resumed = _runner(resume_harness).run(resumed_request)

    assert resumed.status is RunStatus.SUCCEEDED
    assert [
        item["prompt"].split("\n\nReply with JSON only.", 1)[0]
        for item in first_harness.requests + resume_harness.requests
    ] == ["1", "2", "3"]
    assert len(first_harness.requests) + len(resume_harness.requests) == 3


def test_call_result_checkpoint_is_reused_after_restart_before_task_completion() -> None:
    operation_parser = OperationParser()
    operation = operation_parser.parse("brave://harness/invoke")

    class RecordingCallHandler:
        kind = operation.kind

        def __init__(self) -> None:
            self.calls = []

        def handle(self, call, _environment):
            self.calls.append(call)
            return {"accepted": True, "sequence": 1}

    handler = RecordingCallHandler()
    checkpoints = []
    executor = WorkflowTaskExecutor(
        handlers=StepHandlerRegistry([handler]),
        renderer=TemplateRenderer(),
        parser=operation_parser,
        environment=SimpleNamespace(),
        on_checkpoint=lambda path, snapshot: checkpoints.append((path, snapshot)),
        on_step_started=lambda *_args: None,
        on_step_completed=lambda *_args: None,
    )
    scope = {
        "runId": "run-call-recovery",
        "inputs": {},
        "steps": {},
        "context": {},
        "taskResults": {},
        "taskTransitions": {},
        "operationProgress": {},
    }
    task = {"call": "brave://harness/invoke", "with": {"payload": "stable"}}

    first_result, _ = executor._execute_task("Dispatch", task, scope, "0")

    assert first_result == {"accepted": True, "sequence": 1}
    assert len(handler.calls) == 1
    assert checkpoints[0][1]["operationProgress"]["0"]["status"] == "dispatching"
    assert checkpoints[1][1]["operationProgress"]["0"] == {
        "idempotencyKey": "run-call-recovery:0",
        "status": "completed",
        "result": {"accepted": True, "sequence": 1},
    }

    resumed_executor = WorkflowTaskExecutor(
        handlers=StepHandlerRegistry([handler]),
        renderer=TemplateRenderer(),
        parser=operation_parser,
        environment=SimpleNamespace(),
        on_checkpoint=lambda *_args: None,
        on_step_started=lambda *_args: None,
        on_step_completed=lambda *_args: None,
    )
    resumed_result, _ = resumed_executor._execute_task("Dispatch", task, scope, "0")

    assert resumed_result == first_result
    assert len(handler.calls) == 1


def test_call_dispatching_checkpoint_reuses_the_same_idempotency_key_on_restart() -> None:
    operation_parser = OperationParser()
    operation = operation_parser.parse("brave://harness/invoke")

    class RecordingCallHandler:
        kind = operation.kind

        def __init__(self) -> None:
            self.calls = []

        def handle(self, call, _environment):
            self.calls.append(call)
            return {"accepted": True}

    handler = RecordingCallHandler()
    executor = WorkflowTaskExecutor(
        handlers=StepHandlerRegistry([handler]),
        renderer=TemplateRenderer(),
        parser=operation_parser,
        environment=SimpleNamespace(),
        on_checkpoint=lambda *_args: None,
        on_step_started=lambda *_args: None,
        on_step_completed=lambda *_args: None,
    )
    scope = {
        "runId": "run-call-recovery",
        "inputs": {},
        "steps": {},
        "context": {},
        "taskResults": {},
        "taskTransitions": {},
        "operationProgress": {"0": {"idempotencyKey": "run-call-recovery:0", "status": "dispatching"}},
    }

    result, _ = executor._execute_task("Dispatch", {"call": "brave://harness/invoke", "with": {}}, scope, "0")

    assert result == {"accepted": True}
    assert handler.calls[0].idempotency_key == "run-call-recovery:0"
    assert scope["operationProgress"]["0"]["status"] == "completed"


def test_emit_result_checkpoint_is_reused_after_restart() -> None:
    class RecordingEventPort:
        def __init__(self) -> None:
            self.published = []

        def publish(self, event):
            self.published.append(copy.deepcopy(event))

    event_port = RecordingEventPort()
    checkpoints = []
    executor = WorkflowTaskExecutor(
        handlers=StepHandlerRegistry([]),
        renderer=TemplateRenderer(),
        parser=OperationParser(),
        environment=SimpleNamespace(event_port=event_port),
        on_checkpoint=lambda path, snapshot: checkpoints.append((path, snapshot)),
        on_step_started=lambda *_args: None,
        on_step_completed=lambda *_args: None,
    )
    scope = {
        "runId": "run-emit-recovery",
        "inputs": {},
        "steps": {},
        "context": {},
        "taskResults": {},
        "taskTransitions": {},
        "eventProgress": {},
    }
    task = {
        "emit": {
            "event": {
                "with": {
                    "source": "https://brave.example/workflows",
                    "type": "brave.workflow.completed",
                    "data": {"result": "ready"},
                }
            }
        }
    }

    first_result = executor._execute_emit("Publish", task, scope, "0")

    assert len(event_port.published) == 1
    assert checkpoints[0][1]["eventProgress"]["0"]["status"] == "dispatching"
    assert checkpoints[1][1]["eventProgress"]["0"]["status"] == "completed"
    assert checkpoints[1][1]["eventProgress"]["0"]["event"] == first_result

    resumed_result = executor._execute_emit("Publish", task, scope, "0")

    assert resumed_result == first_result
    assert len(event_port.published) == 1


def test_emit_dispatching_checkpoint_republishes_same_cloud_event_id() -> None:
    class RecordingEventPort:
        def __init__(self) -> None:
            self.published = []

        def publish(self, event):
            self.published.append(copy.deepcopy(event))

    event_port = RecordingEventPort()
    executor = WorkflowTaskExecutor(
        handlers=StepHandlerRegistry([]),
        renderer=TemplateRenderer(),
        parser=OperationParser(),
        environment=SimpleNamespace(event_port=event_port),
        on_checkpoint=lambda *_args: None,
        on_step_started=lambda *_args: None,
        on_step_completed=lambda *_args: None,
    )
    event = {
        "source": "https://brave.example/workflows",
        "type": "brave.workflow.completed",
        "data": {"result": "ready"},
    }
    task = {"emit": {"event": {"with": event}}}
    scope = {
        "runId": "run-emit-recovery",
        "inputs": {},
        "steps": {},
        "context": {},
        "taskResults": {},
        "taskTransitions": {},
        "eventProgress": {
            "0": {
                "idempotencyKey": "run-emit-recovery:0",
                "status": "dispatching",
                "event": {
                    **event,
                    "specversion": "1.0",
                    "id": str(uuid.uuid5(uuid.NAMESPACE_URL, "run-emit-recovery:0")),
                },
            }
        },
    }

    result = executor._execute_emit("Publish", task, scope, "0")

    assert event_port.published == [result]
    assert result["id"] == scope["eventProgress"]["0"]["event"]["id"]
    assert scope["eventProgress"]["0"]["status"] == "completed"


def test_awaited_run_result_checkpoint_is_reused_after_restart() -> None:
    class RecordingRunPort:
        def __init__(self) -> None:
            self.calls = []

        def execute_idempotent(self, configuration, idempotency_key):
            self.calls.append((configuration, idempotency_key))
            return ProcessResult(stdout="durable output", stderr="", code=0)

    port = RecordingRunPort()
    checkpoints = []
    executor = WorkflowTaskExecutor(
        handlers=StepHandlerRegistry([]),
        renderer=TemplateRenderer(),
        parser=OperationParser(),
        environment=SimpleNamespace(run_port=port),
        on_checkpoint=lambda path, snapshot: checkpoints.append((path, snapshot)),
        on_step_started=lambda *_args: None,
        on_step_completed=lambda *_args: None,
    )
    scope = {
        "runId": "run-awaited-recovery",
        "inputs": {},
        "steps": {},
        "context": {},
        "taskResults": {},
        "taskTransitions": {},
        "runProgress": {},
    }
    task = {"run": {"shell": {"command": "echo stable"}, "return": "all"}}

    first = executor._execute_run("Process", task, scope, "0")

    assert first == {"stdout": "durable output", "stderr": "", "code": 0}
    assert checkpoints[0][1]["runProgress"]["0"]["status"] == "dispatching"
    assert checkpoints[1][1]["runProgress"]["0"] == {
        "mode": "awaited",
        "status": "completed",
        "idempotencyKey": "run-awaited-recovery:0",
        "result": {"stdout": "durable output", "stderr": "", "code": 0},
    }

    resumed = executor._execute_run("Process", task, scope, "0")

    assert resumed == first
    assert len(port.calls) == 1
    assert port.calls[0][1] == "run-awaited-recovery:0"


def test_awaited_run_dispatching_retries_with_same_idempotency_key() -> None:
    class RecordingRunPort:
        def __init__(self) -> None:
            self.calls = []

        def execute_idempotent(self, configuration, idempotency_key):
            self.calls.append(idempotency_key)
            return ProcessResult(stdout="retried", stderr="", code=7)

    port = RecordingRunPort()
    executor = WorkflowTaskExecutor(
        handlers=StepHandlerRegistry([]),
        renderer=TemplateRenderer(),
        parser=OperationParser(),
        environment=SimpleNamespace(run_port=port),
        on_checkpoint=lambda *_args: None,
        on_step_started=lambda *_args: None,
        on_step_completed=lambda *_args: None,
    )
    scope = {
        "runId": "run-awaited-recovery",
        "inputs": {},
        "steps": {},
        "context": {},
        "taskResults": {},
        "taskTransitions": {},
        "runProgress": {
            "0": {
                "mode": "awaited",
                "status": "dispatching",
                "idempotencyKey": "run-awaited-recovery:0",
            }
        },
    }

    result = executor._execute_run(
        "Process", {"run": {"shell": {"command": "echo stable"}, "return": "code"}}, scope, "0"
    )

    assert result == 7
    assert port.calls == ["run-awaited-recovery:0"]
    assert scope["runProgress"]["0"]["status"] == "completed"


def test_async_run_failed_lifecycle_state_fails_resume(tmp_path: Path) -> None:
    class LifecyclePort(RunPort):
        def execute(self, configuration: dict) -> ProcessResult:
            raise AssertionError("await:false must use start")

        def start(self, configuration: dict, idempotency_key: str) -> ProcessHandle:
            return ProcessHandle("process-failed")

        def get_result(self, process_id: str) -> ProcessResult | None:
            raise AssertionError("reconciliation must use get_status")

        def get_status(self, process_id: str) -> ProcessStatus:
            return ProcessStatus("failed", error="worker exited unsuccessfully")

        def set_expiry(self, process_id: str, expires_at: str) -> None:
            return None

        def cleanup_orphans(self, run_id: str, active_idempotency_keys: set[str]) -> None:
            return None

        def cancel_run(self, run_id: str, reason: str) -> None:
            return None

    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: async-run-failed-lifecycle
  version: "1.0.0"
do:
  - launch:
      run:
        await: false
        shell:
          command: "worker"
"""
    (tmp_path / "async-run-failed-lifecycle.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("async-run-failed-lifecycle")
    port = LifecyclePort()
    request, _ = _request(tmp_path, definition, ExecutionBudget(), CancelToken())

    first = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(request)
    assert first.status is RunStatus.SUCCEEDED
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-test")
    assert checkpoint is not None

    resumed_request = replace(request, resume_point=ResumePoint.from_checkpoint(checkpoint))
    resumed = _runner(ScriptedHarnessPort(_HARNESS, []), run_port=port).run(resumed_request)

    assert resumed.status is RunStatus.FAILED
    assert "process 'process-failed' is failed: worker exited unsuccessfully" in resumed.error_message
