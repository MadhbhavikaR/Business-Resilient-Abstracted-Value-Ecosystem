"""Lists and runs Serverless workflows. Owns per-run storage and input checks."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from brave_core_sdk.workflow import ServerlessWorkflowCatalog
from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition

from brave_workflows.composition.brave_workflows_workflow_runner_factory import WorkflowRunnerFactory
from brave_workflows.git.brave_workflows_git_transaction_factory import GitTransactionFactory
from brave_workflows.kernel.brave_workflows_cancel_token import CancelToken
from brave_workflows.kernel.brave_workflows_clock import Clock
from brave_workflows.kernel.brave_workflows_execution_budget import ExecutionBudget
from brave_workflows.kernel.brave_workflows_file_checkpoint_store import FileCheckpointStore
from brave_workflows.kernel.brave_workflows_id_source import IdSource
from brave_workflows.kernel.brave_workflows_jsonl_run_event_sink import JsonlRunEventSink
from brave_workflows.kernel.brave_workflows_run_status import RunStatus
from brave_workflows.services.brave_workflows_run_liveness_policy import RunLivenessPolicy
from brave_workflows.settings.brave_workflows_workflow_settings import WorkflowSettings
from brave_workflows.workflow.brave_workflows_json_schema_validator import JsonSchemaValidator
from brave_workflows.workflow.brave_workflows_resume_point import ResumePoint
from brave_workflows.workflow.brave_workflows_workflow_run_request import WorkflowRunRequest
from brave_workflows.workflow.brave_workflows_workflow_run_result import WorkflowRunResult

_EVENTS_FILE = "events.jsonl"
_RUN_ID_PREFIX = "run"


class WorkflowService:
    """Application service behind the CLI commands and the ``workflow.service`` export.

    Args:
        catalog: Validated workflows, indexed by id.
        runner_factory: Builds a runner for each run.
        settings: Runtime limits and directories.
        clock: Source of event timestamps.
        id_source: Source of run identifiers.
        validator: Checks workflow inputs against the declared input schema.
        git_factory: Creates the Git transaction of each run.
    """

    def __init__(
        self,
        catalog: ServerlessWorkflowCatalog,
        runner_factory: WorkflowRunnerFactory,
        settings: WorkflowSettings,
        clock: Clock,
        id_source: IdSource,
        validator: JsonSchemaValidator,
        git_factory: GitTransactionFactory,
    ) -> None:
        self._catalog = catalog
        self._runner_factory = runner_factory
        self._settings = settings
        self._clock = clock
        self._id_source = id_source
        self._validator = validator
        self._git_factory = git_factory
        self._liveness = RunLivenessPolicy(settings.stale_run_seconds)

    def list_workflows(self) -> list[dict[str, Any]]:
        """Return id, default inputs, and input schema for every workflow."""
        return [
            {
                "id": workflow_id,
                "default_inputs": self._definition(workflow_id).default_inputs,
                "input_schema": self._definition(workflow_id).input_schema,
            }
            for workflow_id in self._catalog.ids()
        ]

    def run_directory(self, run_id: str) -> Path:
        """Return the directory that holds the checkpoint and event log of a run."""
        return self._settings.runs_dir / run_id

    def run(self, workflow_id: str, inputs: dict[str, Any]) -> WorkflowRunResult:
        """Validate inputs, execute the workflow, and return its terminal result.

        Raises:
            ValueError: If the workflow is unknown or the inputs fail the input schema.
        """
        definition = self._definition(workflow_id)
        merged = {**self._schema_defaults(definition.input_schema), **definition.default_inputs, **inputs}
        self._check_inputs(workflow_id, merged, definition.input_schema)
        run_id = self._id_source.new_id(_RUN_ID_PREFIX)
        return self._execute(run_id, definition, merged, resume_point=None)

    @staticmethod
    def _schema_defaults(schema: dict[str, Any]) -> dict[str, Any]:
        """Return the ``default`` value of each input property that declares one."""
        properties = schema.get("properties") if isinstance(schema, dict) else None
        if not isinstance(properties, dict):
            return {}
        return {
            name: spec["default"]
            for name, spec in properties.items()
            if isinstance(spec, dict) and "default" in spec
        }

    def resume(self, run_id: str) -> WorkflowRunResult:
        """Continue a stopped run from the position in its last checkpoint.

        Completed steps keep their stored outputs. The run does not repeat them.
        A run that already succeeded cannot be resumed. A run marked running
        resumes only after its heartbeat is older than ``stale_run_seconds``.

        Raises:
            ValueError: If the run has no checkpoint, the checkpoint is malformed,
                the run already succeeded or may still be running, or its workflow
                is no longer loaded.
        """
        checkpoint = self._checkpoints().load(run_id)
        if checkpoint is None:
            raise ValueError(
                f"no checkpoint for run {run_id!r}. fix: check the run id with the run "
                "directory printed by workflow:run"
            )
        status = RunStatus(checkpoint.get("status"))
        if status is RunStatus.SUCCEEDED:
            raise ValueError(f"run {run_id!r} already succeeded. fix: start a new run instead")
        self._liveness.check_resumable(run_id, checkpoint, self._clock.now_iso())
        definition = self._definition(str(checkpoint.get("workflowId")))
        inputs = checkpoint.get("inputs")
        if not isinstance(inputs, dict):
            raise ValueError(
                f"checkpoint for run {run_id!r} has no inputs. fix: rerun the workflow, "
                "because checkpoints written before resume support cannot be resumed"
            )
        resume_point = ResumePoint.from_checkpoint(checkpoint)
        return self._execute(run_id, definition, inputs, resume_point)

    def _checkpoints(self) -> FileCheckpointStore:
        return FileCheckpointStore(self._settings.runs_dir)

    def _execute(
        self,
        run_id: str,
        definition: ServerlessWorkflowDefinition,
        inputs: dict[str, Any],
        resume_point: ResumePoint | None,
    ) -> WorkflowRunResult:
        run_dir = self.run_directory(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        request = WorkflowRunRequest(
            definition=definition,
            run_id=run_id,
            inputs=inputs,
            budget=ExecutionBudget(
                max_transitions=self._settings.max_transitions,
                max_ai_attempts=self._settings.max_ai_attempts,
            ),
            cancel_token=CancelToken(),
            clock=self._clock,
            id_source=self._id_source,
            checkpoint_store=self._checkpoints(),
            sinks=(JsonlRunEventSink(run_dir / _EVENTS_FILE),),
            resume_point=resume_point,
            git_transaction=self._git_factory.create(run_dir, Path.cwd()),
        )
        return self._runner_factory.create().run(request)

    def _definition(self, workflow_id: str) -> ServerlessWorkflowDefinition:
        definition = self._catalog.get(workflow_id)
        if definition is None:
            raise ValueError(f"unknown workflow: {workflow_id!r}")
        return definition

    def _check_inputs(self, workflow_id: str, inputs: dict[str, Any], schema: dict[str, Any]) -> None:
        if not schema:
            return
        errors = self._validator.validate(inputs, schema)
        if errors:
            raise ValueError(f"invalid inputs for {workflow_id!r}: {'; '.join(errors)}")
