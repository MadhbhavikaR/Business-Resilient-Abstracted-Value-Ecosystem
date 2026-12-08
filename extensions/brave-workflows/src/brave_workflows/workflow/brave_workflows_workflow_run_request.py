"""Input of one workflow run."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import json
from dataclasses import dataclass, field
from typing import Any

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition

from brave_workflows.kernel.brave_workflows_cancel_token import CancelToken
from brave_workflows.git.brave_workflows_git_transaction import GitTransaction
from brave_workflows.kernel.brave_workflows_checkpoint_store import CheckpointStore
from brave_workflows.kernel.brave_workflows_clock import Clock
from brave_workflows.kernel.brave_workflows_execution_budget import ExecutionBudget
from brave_workflows.kernel.brave_workflows_id_source import IdSource
from brave_workflows.kernel.brave_workflows_run_event_sink import RunEventSink
from brave_workflows.workflow.brave_workflows_resume_point import ResumePoint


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
        secrets: Host-resolved secret values exposed only to permitted runtime-expression contexts.
        authorization: Host-resolved authorization descriptors exposed only to permitted contexts.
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
    secrets: Mapping[str, Any] = field(default_factory=dict)
    authorization: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate and detach host runtime descriptors from caller-owned mappings."""
        for name in ("secrets", "authorization"):
            descriptor = getattr(self, name)
            if not isinstance(descriptor, Mapping) or any(not isinstance(key, str) for key in descriptor):
                raise ValueError(f"workflow runtime {name} must be a mapping with string keys")
            try:
                detached = json.loads(json.dumps(dict(descriptor), allow_nan=False))
            except (TypeError, ValueError) as error:
                raise ValueError(f"workflow runtime {name} must contain JSON-compatible values") from error
            object.__setattr__(self, name, detached)
