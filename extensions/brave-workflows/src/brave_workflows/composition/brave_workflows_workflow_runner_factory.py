"""Builds a fully wired WorkflowRunner from settings and a capability port."""

from __future__ import annotations

from brave_workflows.settings.brave_workflows_workflow_settings import WorkflowSettings
from brave_workflows.workflow.brave_workflows_capability_port import CapabilityPort
from brave_workflows.workflow.brave_workflows_capability_step_handler import CapabilityStepHandler
from brave_workflows.workflow.brave_workflows_command_port import CommandPort
from brave_workflows.workflow.brave_workflows_command_step_handler import CommandStepHandler
from brave_workflows.workflow.brave_workflows_harness_step_handler import HarnessStepHandler
from brave_workflows.workflow.brave_workflows_http_step_handler import HttpStepHandler
from brave_workflows.workflow.brave_workflows_harness_step_policy import HarnessStepPolicy
from brave_workflows.workflow.brave_workflows_json_reply_parser import JsonReplyParser
from brave_workflows.workflow.brave_workflows_json_schema_validator import JsonSchemaValidator
from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_standard_call_port import StandardCallPort
from brave_workflows.workflow.brave_workflows_standard_call_step_handler import StandardCallStepHandler
from brave_workflows.workflow.brave_workflows_event_port import WorkflowEventPort
from brave_workflows.workflow.brave_workflows_run_port import RunPort
from brave_workflows.workflow.brave_workflows_step_handler_registry import StepHandlerRegistry
from brave_workflows.workflow.brave_workflows_template_renderer import TemplateRenderer
from brave_workflows.workflow.brave_workflows_unavailable_command_port import UnavailableCommandPort
from brave_workflows.workflow.brave_workflows_validate_step_handler import ValidateStepHandler
from brave_workflows.workflow.brave_workflows_workflow_runner import WorkflowRunner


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
        event_port: WorkflowEventPort | None = None,
        run_port: RunPort | None = None,
        standard_call_port: StandardCallPort | None = None,
    ) -> None:
        self._settings = settings
        self._capability_port = capability_port
        self._command_port: CommandPort = command_port or UnavailableCommandPort()
        self._event_port = event_port
        self._run_port = run_port
        self._standard_call_port = standard_call_port

    def create(self) -> WorkflowRunner:
        """Return a runner that uses the configured ports."""
        policy = HarnessStepPolicy(
            default_harness=self._settings.default_harness,
            timeout_seconds=self._settings.harness_timeout_seconds,
            max_attempts=self._settings.harness_max_attempts,
        )
        validator = JsonSchemaValidator()
        registered_handlers = [
            CapabilityStepHandler(self._capability_port),
            HttpStepHandler(),
            CommandStepHandler(self._command_port),
            ValidateStepHandler(validator),
            HarnessStepHandler(self._capability_port, policy, JsonReplyParser(), validator),
        ]
        if self._standard_call_port is not None:
            registered_handlers.extend(
                StandardCallStepHandler(kind, self._standard_call_port)
                for kind in (
                    OperationKind.OPENAPI,
                    OperationKind.GRPC,
                    OperationKind.ASYNCAPI,
                    OperationKind.A2A,
                    OperationKind.MCP,
                )
            )
        handlers = StepHandlerRegistry(registered_handlers)
        return WorkflowRunner(
            handlers, TemplateRenderer(), OperationParser(), self._event_port, self._run_port
        )
