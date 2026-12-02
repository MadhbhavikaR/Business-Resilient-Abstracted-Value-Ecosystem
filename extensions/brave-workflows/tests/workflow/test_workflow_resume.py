"""Resume and timeout behaviour of the runner: checkpoints, TIMED_OUT, and resume points."""

from pathlib import Path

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
from brave_core_sdk.workflow import ServerlessWorkflowCatalog
from fakes.scripted_harness_port import ScriptedHarnessPort, outcome

_TWO_STATE_WORKFLOW = """
document:
  dsl: "1.0.0"
  namespace: brave
  name: two_state
  version: "1.0.0"
do:
  - Draft:
      call: brave://harness/invoke
      with:
        prompt: "Draft ${ .inputs.topic }"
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
        prompt: "Publish ${ .inputs.topic }"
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
