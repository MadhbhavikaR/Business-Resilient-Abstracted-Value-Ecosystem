"""Resume and timeout behaviour of the runner: checkpoints, TIMED_OUT, and resume points."""

import copy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import brave_workflows.workflow.brave_workflows_task_tree_executor as task_tree_executor

from brave_workflows.composition.brave_workflows_workflow_runner_factory import WorkflowRunnerFactory
from brave_workflows.kernel.brave_workflows_cancel_token import CancelToken
from brave_workflows.kernel.brave_workflows_execution_budget import ExecutionBudget
from brave_workflows.kernel.brave_workflows_file_checkpoint_store import FileCheckpointStore
from brave_workflows.kernel.brave_workflows_memory_run_event_sink import MemoryRunEventSink
from brave_workflows.kernel.brave_workflows_run_event_type import RunEventType
from brave_workflows.kernel.brave_workflows_run_status import RunStatus
from brave_workflows.kernel.brave_workflows_system_clock import SystemClock
from brave_workflows.kernel.brave_workflows_uuid_id_source import UuidIdSource
from brave_workflows.settings.brave_workflows_workflow_settings import WorkflowSettings
from brave_workflows.workflow.brave_workflows_resume_point import ResumePoint
from brave_workflows.workflow.brave_workflows_run_position import RunPosition
from brave_workflows.workflow.brave_workflows_workflow_run_request import WorkflowRunRequest
from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
from brave_core_sdk.workflow import ServerlessWorkflowCatalog
from fakes.scripted_harness_port import ScriptedHarnessPort, outcome

_TWO_STATE_WORKFLOW = """
document:
  dsl: "1.0.0"
  namespace: brave
  name: two-state
  version: "1.0.0"
do:
  - RememberTopic:
      set:
        topic: "${ .topic }"
  - Draft:
      call: brave://harness/invoke
      with:
        prompt: "Draft ${ $context.topic }"
        outputSchema:
          type: object
          required: [title]
          properties:
            title:
              type: string
      output:
        as: "${ .steps.Draft }"
  - Publish:
      call: brave://harness/invoke
      with:
        prompt: "Publish ${ $context.topic }"
        outputSchema:
          type: object
          required: [title]
          properties:
            title:
              type: string
      output:
        as: "${ .steps.Publish }"
      then: end
"""

_GOOD = outcome("completed", text='{"title": "T"}')
_TIMED_OUT = outcome("timed_out")


def _definition(tmp_path: Path):
    (tmp_path / "two-state.yaml").write_text(_TWO_STATE_WORKFLOW, encoding="utf-8")
    return ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("two-state")


def _runner(harness: ScriptedHarnessPort):
    settings = WorkflowSettings.from_config({"default_harness": "fake"}, Path(__file__).resolve().parents[2])
    return WorkflowRunnerFactory(settings, harness).create()


def _request(
    tmp_path: Path,
    definition,
    sink: MemoryRunEventSink,
    resume_point: ResumePoint | None = None,
) -> WorkflowRunRequest:
    return WorkflowRunRequest(
        definition=definition,
        run_id="run-resume",
        inputs={"topic": "BRAVE"},
        budget=ExecutionBudget(max_transitions=10, max_ai_attempts=10),
        cancel_token=CancelToken(),
        clock=SystemClock(),
        id_source=UuidIdSource(),
        checkpoint_store=FileCheckpointStore(tmp_path / "runs"),
        sinks=[sink],
        resume_point=resume_point,
    )


def _interrupted_run(tmp_path: Path):
    """Run Draft to success, then time out Publish. Return the definition."""
    definition = _definition(tmp_path)
    harness = ScriptedHarnessPort("fake", [_GOOD, _TIMED_OUT])
    result = _runner(harness).run(_request(tmp_path, definition, MemoryRunEventSink()))
    assert result.status is RunStatus.TIMED_OUT
    return definition


def test_timeout_yields_timed_out_status_not_failed(tmp_path: Path) -> None:
    definition = _definition(tmp_path)
    sink = MemoryRunEventSink()
    harness = ScriptedHarnessPort("fake", [_TIMED_OUT])
    result = _runner(harness).run(_request(tmp_path, definition, sink))

    assert result.status is RunStatus.TIMED_OUT
    assert "timed out" in result.error_message.lower()
    types = [event.event_type for event in sink.events]
    assert RunEventType.WORKFLOW_TIMED_OUT.value in types
    assert RunEventType.WORKFLOW_FAILED.value not in types


def test_timed_out_run_checkpoint_holds_position_and_completed_steps(tmp_path: Path) -> None:
    _interrupted_run(tmp_path)

    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-resume")

    assert checkpoint is not None
    assert checkpoint["status"] == RunStatus.TIMED_OUT.value
    assert checkpoint["inputs"] == {"topic": "BRAVE"}
    assert checkpoint["position"] == {"stateName": None, "actionIndex": 0}
    assert checkpoint["completedTaskPaths"] == ["0", "1"]
    assert set(checkpoint["steps"]) == {"Draft"}


def test_resume_continues_from_timed_out_state_without_repeating_completed_steps(
    tmp_path: Path,
) -> None:
    definition = _interrupted_run(tmp_path)
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-resume")
    resume_point = ResumePoint.from_checkpoint(checkpoint)
    sink = MemoryRunEventSink()
    harness = ScriptedHarnessPort("fake", [_GOOD])
    result = _runner(harness).run(_request(tmp_path, definition, sink, resume_point))

    assert result.status is RunStatus.SUCCEEDED
    assert set(result.steps) == {"Draft", "Publish"}
    assert len(harness.requests) == 1
    assert harness.requests[0]["prompt"].startswith("Publish BRAVE")
    types = [event.event_type for event in sink.events]
    assert RunEventType.WORKFLOW_RESUMED.value in types
    assert RunEventType.WORKFLOW_STARTED.value not in types


def test_resume_point_past_last_action_fails_run(tmp_path: Path) -> None:
    definition = _definition(tmp_path)
    resume_point = ResumePoint(
        steps={"Draft": {"title": "T"}},
        position=RunPosition(state_name="Publish", action_index=5),
    )
    harness = ScriptedHarnessPort("fake", [])

    request = _request(tmp_path, definition, MemoryRunEventSink(), resume_point)

    result = _runner(harness).run(request)

    assert result.status is RunStatus.FAILED
    assert "past the last action" in result.error_message
    assert harness.requests == []


def test_resume_skips_completed_nested_tasks_and_restores_context(tmp_path: Path) -> None:
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: nested-resume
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
              as: "${ .steps.Draft }"
        - Publish:
            call: brave://harness/invoke
            with:
              prompt: "${ .data.title }"
              outputSchema:
                type: object
                required: [title]
                properties:
                  title:
                    type: string
            output:
              as: "${ .steps.Publish }"
"""
    (tmp_path / "nested-resume.yaml").write_text(workflow, encoding="utf-8")
    definition = ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("nested-resume")
    first_harness = ScriptedHarnessPort("fake", [_GOOD, _TIMED_OUT])
    first_result = _runner(first_harness).run(_request(tmp_path, definition, MemoryRunEventSink()))

    assert first_result.status is RunStatus.TIMED_OUT
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-resume")
    assert checkpoint is not None
    assert "0" in checkpoint["completedTaskPaths"]
    assert "1/do/0" in checkpoint["completedTaskPaths"]
    assert checkpoint["workflowContext"]["context"]["greeting"] == "BRAVE ready"

    resume_point = ResumePoint.from_checkpoint(checkpoint)
    resumed_harness = ScriptedHarnessPort("fake", [_GOOD])
    resumed_result = _runner(resumed_harness).run(
        _request(tmp_path, definition, MemoryRunEventSink(), resume_point)
    )

    assert resumed_result.status is RunStatus.SUCCEEDED
    assert len(resumed_harness.requests) == 1
    assert resumed_harness.requests[0]["prompt"].startswith("T")
    assert set(resumed_result.steps) == {"Draft", "Publish"}


def _duration_wait_definition(tmp_path: Path):
    workflow = """document:
  dsl: "1.0.0"
  namespace: brave
  name: durable-wait
  version: "1.0.0"
do:
  - Container:
      do:
        - Pause:
            wait: PT10S
        - Continue:
            call: brave://harness/invoke
            with:
              prompt: "Continue ${ .topic }"
              outputSchema:
                type: object
                required: [title]
                properties:
                  title:
                    type: string
            then: end
"""
    (tmp_path / "durable-wait.yaml").write_text(workflow, encoding="utf-8")
    return ServerlessWorkflowCatalog.load_from_directory(tmp_path).get("durable-wait")


def _interrupt_duration_wait(tmp_path: Path, definition, monkeypatch) -> dict:
    def interrupt_wait(_seconds: float) -> None:
        raise WorkflowCancelledError("simulated process interruption")

    with monkeypatch.context() as interruption:
        interruption.setattr(task_tree_executor.time, "sleep", interrupt_wait)
        result = _runner(ScriptedHarnessPort("fake", [])).run(
            _request(tmp_path, definition, MemoryRunEventSink())
        )
    assert result.status is RunStatus.CANCELLED
    checkpoint = FileCheckpointStore(tmp_path / "runs").load("run-resume")
    assert checkpoint is not None
    return checkpoint


def test_duration_wait_resumes_from_persisted_deadline(tmp_path: Path, monkeypatch) -> None:
    definition = _duration_wait_definition(tmp_path)
    checkpoint = _interrupt_duration_wait(tmp_path, definition, monkeypatch)
    store = FileCheckpointStore(tmp_path / "runs")
    wait_progress = checkpoint["workflowContext"]["waitProgress"]
    wait_path = "0/do/0"
    assert wait_path in wait_progress
    assert "deadlineAt" in wait_progress[wait_path]
    assert wait_path not in checkpoint["completedTaskPaths"]

    invalid_checkpoint = copy.deepcopy(checkpoint)
    invalid_checkpoint["workflowContext"]["waitProgress"][wait_path]["deadlineAt"] = "2026-12-03T10:00:00"
    store.save("run-resume", invalid_checkpoint)
    invalid_result = _runner(ScriptedHarnessPort("fake", [])).run(
        _request(
            tmp_path,
            definition,
            MemoryRunEventSink(),
            ResumePoint.from_checkpoint(invalid_checkpoint),
        )
    )
    assert invalid_result.status is RunStatus.FAILED
    assert "must include a timezone" in invalid_result.error_message

    wait_progress[wait_path]["deadlineAt"] = (
        datetime.now(timezone.utc) + timedelta(milliseconds=150)
    ).isoformat()
    store.save("run-resume", checkpoint)
    resume_point = ResumePoint.from_checkpoint(checkpoint)

    real_sleep = task_tree_executor.time.sleep
    sleep_calls: list[float] = []

    def record_sleep(seconds: float) -> None:
        sleep_calls.append(seconds)
        real_sleep(seconds)

    monkeypatch.setattr(task_tree_executor.time, "sleep", record_sleep)
    harness = ScriptedHarnessPort("fake", [_GOOD])
    resumed = _runner(harness).run(_request(tmp_path, definition, MemoryRunEventSink(), resume_point))

    assert resumed.status is RunStatus.SUCCEEDED
    assert len(harness.requests) == 1
    assert sleep_calls
    final_checkpoint = store.load("run-resume")
    assert final_checkpoint is not None
    assert final_checkpoint["workflowContext"]["waitProgress"] == {}


def test_expired_duration_wait_resumes_without_sleeping(tmp_path: Path, monkeypatch) -> None:
    definition = _duration_wait_definition(tmp_path)
    checkpoint = _interrupt_duration_wait(tmp_path, definition, monkeypatch)
    store = FileCheckpointStore(tmp_path / "runs")
    wait_progress = checkpoint["workflowContext"]["waitProgress"]
    wait_progress["0/do/0"]["deadlineAt"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    store.save("run-resume", checkpoint)

    def unexpected_sleep(_seconds: float) -> None:
        raise AssertionError("an expired wait must not sleep")

    monkeypatch.setattr(task_tree_executor.time, "sleep", unexpected_sleep)
    harness = ScriptedHarnessPort("fake", [_GOOD])
    resumed = _runner(harness).run(
        _request(
            tmp_path,
            definition,
            MemoryRunEventSink(),
            ResumePoint.from_checkpoint(checkpoint),
        )
    )

    assert resumed.status is RunStatus.SUCCEEDED
    assert len(harness.requests) == 1
