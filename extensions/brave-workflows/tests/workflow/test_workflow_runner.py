"""Runner behaviour: control flow, retries, budgets, cancellation, and events."""

import logging
from dataclasses import replace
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
from brave_workflows.workflow.brave_workflows_capability_step_handler import CapabilityStepHandler
from brave_workflows.workflow.brave_workflows_command_step_handler import CommandStepHandler
from brave_workflows.workflow.brave_workflows_harness_step_handler import HarnessStepHandler
from brave_workflows.workflow.brave_workflows_harness_step_policy import HarnessStepPolicy
from brave_workflows.workflow.brave_workflows_json_reply_parser import JsonReplyParser
from brave_workflows.workflow.brave_workflows_json_schema_validator import JsonSchemaValidator
from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
from brave_workflows.workflow.brave_workflows_step_handler_registry import StepHandlerRegistry
from brave_workflows.workflow.brave_workflows_template_renderer import TemplateRenderer
from brave_workflows.workflow.brave_workflows_unavailable_command_port import UnavailableCommandPort
from brave_workflows.workflow.brave_workflows_validate_step_handler import ValidateStepHandler
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_workflows.workflow.brave_workflows_workflow_run_request import WorkflowRunRequest
from brave_workflows.workflow.brave_workflows_workflow_runner import WorkflowRunner
from brave_core_sdk.workflow import ServerlessWorkflowCatalog
from fakes.no_capability_port import NoCapabilityPort
from fakes.recording_git_transaction import RecordingGitTransaction
from fakes.scripted_harness_port import ScriptedHarnessPort, outcome

_HARNESS = "fake"

_ONE_STATE_WORKFLOW = """
document:
  dsl: "1.0.0"
  namespace: brave
  name: one_state
  version: "1.0.0"
do:
  - Draft:
      call: brave://harness/invoke
      with:
        prompt: "Say ${ .inputs.topic }"
        outputSchema:
          type: object
          required: [title]
          properties:
            title:
              type: string
        maxAttempts: 2
      output:
        as: "${ .steps.Draft }"
      then: end
"""
