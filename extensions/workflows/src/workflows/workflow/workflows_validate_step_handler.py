"""Strategy that checks a value against a JSON Schema."""

from __future__ import annotations

from typing import Any

from workflows.kernel.workflows_run_event_type import RunEventType
from workflows.workflow.workflows_eventing_step_handler import EventingStepHandler
from workflows.workflow.workflows_json_schema_validator import JsonSchemaValidator
from workflows.workflow.workflows_operation_kind import OperationKind
from workflows.workflow.workflows_step_arguments import optional_object
from workflows.workflow.workflows_step_call import StepCall
from workflows.workflow.workflows_step_environment import StepEnvironment
from workflows.workflow.workflows_workflow_step_error import WorkflowStepError


class ValidateStepHandler(EventingStepHandler):
    """Fails the step when ``value`` does not match ``schema``.

    Args:
        validator: JSON Schema checker.
    """

    requested_event = RunEventType.VALIDATION_REQUESTED.value
    completed_event = RunEventType.VALIDATION_PASSED.value
    failed_event = RunEventType.VALIDATION_FAILED.value

    def __init__(self, validator: JsonSchemaValidator) -> None:
        self._validator = validator

    @property
    def kind(self) -> OperationKind:
        """Return the validate operation kind."""
        return OperationKind.VALIDATE

    def execute(self, call: StepCall, env: StepEnvironment) -> dict[str, Any]:
        """Return ``valid: true`` or raise with every schema error."""
        schema = optional_object(call, "schema")
        if schema is None:
            raise WorkflowStepError(f"step '{call.step_name}' requires an object 'schema'")
        errors = self._validator.validate(call.arguments.get("value"), schema)
        if errors:
            raise WorkflowStepError(f"step '{call.step_name}' failed validation: {'; '.join(errors)}")
        return {"valid": True, "errors": []}
