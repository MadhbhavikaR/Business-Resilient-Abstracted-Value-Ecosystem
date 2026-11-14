"""Input of one workflow run."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition

from workflows.kernel.workflows_cancel_token import CancelToken
from workflows.git.workflows_git_transaction import GitTransaction
from workflows.kernel.workflows_checkpoint_store import CheckpointStore
from workflows.kernel.workflows_clock import Clock
from workflows.kernel.workflows_execution_budget import ExecutionBudget
from workflows.kernel.workflows_id_source import IdSource
from workflows.kernel.workflows_run_event_sink import RunEventSink
from workflows.workflow.workflows_resume_point import ResumePoint


@dataclass(frozen=True)
class WorkflowRunRequest:
    """Everything one run needs. The caller owns the services it passes in.

    Attributes:
        definition: Validated Serverless workflow.
        run_id: Identifier of this run.
        inputs: Caller-supplied workflow inputs.
        budget: Limits for transitions and AI attempts.
        cancel_token: Set by the caller to cancel the run.
        clock: Source of event timestamps.
        id_source: Source of event identifiers.
        checkpoint_store: Receives a checkpoint after each step.
        sinks: Receive every run event in order.
        resume_point: State to continue from. None starts a new run at the start state.
        git_transaction: Tracks repository changes of the run. None turns the layer off.
    """

    definition: ServerlessWorkflowDefinition
    run_id: str
    inputs: dict[str, Any]
    budget: ExecutionBudget
    cancel_token: CancelToken
    clock: Clock
    id_source: IdSource
    checkpoint_store: CheckpointStore
    sinks: Sequence[RunEventSink] = field(default_factory=tuple)
    resume_point: ResumePoint | None = None
    git_transaction: GitTransaction | None = None
