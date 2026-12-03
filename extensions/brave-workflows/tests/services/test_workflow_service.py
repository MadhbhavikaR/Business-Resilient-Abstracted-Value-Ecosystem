"""Workflow service, service capability routing, and the extension entry point."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from brave_workflows.composition.brave_workflows_workflow_runner_factory import WorkflowRunnerFactory
from brave_workflows.git.brave_workflows_git_transaction_factory import GitTransactionFactory
from brave_workflows.brave_workflows_extension import WorkflowsExtension
from brave_workflows.kernel.brave_workflows_file_checkpoint_store import FileCheckpointStore
from brave_workflows.kernel.brave_workflows_system_clock import SystemClock
from brave_workflows.kernel.brave_workflows_uuid_id_source import UuidIdSource
from brave_workflows.services.brave_workflows_service_capability_port import ServiceCapabilityPort
from brave_workflows.services.brave_workflows_workflow_service import WorkflowService
from brave_workflows.settings.brave_workflows_workflow_settings import WorkflowSettings
from brave_workflows.workflow.brave_workflows_json_schema_validator import JsonSchemaValidator
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_core_sdk.workflow import ServerlessWorkflowCatalog
from fakes.echo import Echo

_EXTENSION_ROOT = Path(__file__).resolve().parents[2]


def _service(tmp_path: Path) -> WorkflowService:
    settings = WorkflowSettings.from_config({"runs_dir": str(tmp_path / "runs")}, _EXTENSION_ROOT)
    catalog = ServerlessWorkflowCatalog.load_from_directory(settings.workflows_dir)
    port = ServiceCapabilityPort(lambda: {})
    return WorkflowService(
        catalog=catalog,
        runner_factory=WorkflowRunnerFactory(settings, port),
        settings=settings,
        clock=SystemClock(),
        id_source=UuidIdSource(),
        validator=JsonSchemaValidator(),
        git_factory=GitTransactionFactory(settings.runs_dir),
    )


def test_list_workflows_reports_sample(tmp_path: Path) -> None:
    listing = _service(tmp_path).list_workflows()

    assert any("draft-summary" in str(item) for item in listing)


def test_run_rejects_unknown_workflow(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        _service(tmp_path).run("no_such_workflow", {})


def test_run_rejects_inputs_that_fail_schema(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        _service(tmp_path).run("draft-summary", {"topic": 5})


def test_capability_port_routes_to_service_method() -> None:
    port = ServiceCapabilityPort(lambda: {"echo": Echo()})

    assert port.invoke("echo:shout", {"text": "brave"}) == {"text": "BRAVE"}


def test_capability_port_rejects_private_methods() -> None:
    port = ServiceCapabilityPort(lambda: {"echo": Echo()})

    with pytest.raises(WorkflowError):
        port.invoke("echo:_hidden", {})


def test_capability_port_rejects_unknown_service() -> None:
    port = ServiceCapabilityPort(lambda: {})

    with pytest.raises(WorkflowError):
        port.invoke("missing:shout", {})


def test_extension_entry_point_is_importable() -> None:
    assert isinstance(WorkflowsExtension(), WorkflowsExtension)


def test_resume_rejects_run_without_checkpoint(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no checkpoint"):
        _service(tmp_path).resume("run-missing")


def test_resume_rejects_run_that_already_succeeded(tmp_path: Path) -> None:
    service = _service(tmp_path)
    FileCheckpointStore(service.run_directory("run-done").parent).save(
        "run-done",
        {
            "runId": "run-done",
            "workflowId": "draft-summary",
            "status": "succeeded",
            "inputs": {"topic": "BRAVE"},
            "steps": {},
            "position": {"stateName": None, "actionIndex": 0},
        },
    )

    with pytest.raises(ValueError, match="already succeeded"):
        service.resume("run-done")


def test_resume_rejects_running_run_with_fresh_heartbeat(tmp_path: Path) -> None:
    service = _service(tmp_path)
    FileCheckpointStore(service.run_directory("run-live").parent).save(
        "run-live",
        {
            "runId": "run-live",
            "workflowId": "draft-summary",
            "status": "running",
            "inputs": {"topic": "BRAVE"},
            "steps": {},
            "heartbeatAt": SystemClock().now_iso(),
            "position": {"stateName": "Draft", "actionIndex": 0},
        },
    )

    with pytest.raises(ValueError, match="may still be running"):
        service.resume("run-live")


def test_resume_rejects_checkpoint_without_inputs(tmp_path: Path) -> None:
    service = _service(tmp_path)
    FileCheckpointStore(service.run_directory("run-old").parent).save(
        "run-old",
        {
            "runId": "run-old",
            "workflowId": "draft-summary",
            "status": "failed",
            "steps": {},
            "position": {"stateName": "Draft", "actionIndex": 0},
        },
    )

    with pytest.raises(ValueError, match="fix: rerun"):
        service.resume("run-old")


def test_run_applies_schema_defaults_before_validation(tmp_path: Path, monkeypatch) -> None:
    service = _service(tmp_path)
    definition = SimpleNamespace(
        default_inputs={"tone": "formal"},
        input_schema={
            "type": "object",
            "required": ["topic", "tone", "length"],
            "properties": {
                "topic": {"type": "string"},
                "tone": {"type": "string", "default": "neutral"},
                "length": {"type": "integer", "default": 3},
            },
        },
    )
    captured: dict[str, object] = {}
    monkeypatch.setattr(service, "_definition", lambda _workflow_id: definition)
    monkeypatch.setattr(
        service,
        "_execute",
        lambda _run_id, _definition, merged, resume_point: captured.update(merged=merged),
    )

    service.run("any_workflow", {"topic": "release"})

    assert captured["merged"] == {"topic": "release", "tone": "formal", "length": 3}
