"""Builds a fully wired WorkflowRunner from settings and a capability port."""

from __future__ import annotations

from workflows.settings.workflows_workflow_settings import WorkflowSettings
from workflows.workflow.workflows_capability_port import CapabilityPort
from workflows.workflow.workflows_capability_step_handler import CapabilityStepHandler
from workflows.workflow.workflows_command_port import CommandPort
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
from workflows.workflow.workflows_workflow_runner import WorkflowRunner


class WorkflowRunnerFactory:
    """Creates runners. Harness calls go through the capability port.

    A harness step calls ``agents.invoke.<harness>:invoke``. An add-on
    extension provides that service. Adding a harness adds an extension. The
    workflow runtime does not change.
    """

    def __init__(
        self,
        settings: WorkflowSettings,
        capability_port: CapabilityPort,
        command_port: CommandPort | None = None,
    ) -> None:
        self._settings = settings
        self._capability_port = capability_port
        self._command_port: CommandPort = command_port or UnavailableCommandPort()

    def create(self) -> WorkflowRunner:
        """Return a runner that uses the configured ports."""
        policy = HarnessStepPolicy(
            default_harness=self._settings.default_harness,
            timeout_seconds=self._settings.harness_timeout_seconds,
            max_attempts=self._settings.harness_max_attempts,
        )
        validator = JsonSchemaValidator()
        handlers = StepHandlerRegistry(
            [
                CapabilityStepHandler(self._capability_port),
                CommandStepHandler(self._command_port),
                ValidateStepHandler(validator),
                HarnessStepHandler(self._capability_port, policy, JsonReplyParser(), validator),
            ]
        )
        return WorkflowRunner(handlers, TemplateRenderer(), OperationParser())
