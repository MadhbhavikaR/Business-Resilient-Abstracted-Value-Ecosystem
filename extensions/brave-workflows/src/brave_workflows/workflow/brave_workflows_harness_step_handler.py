"""Strategy that sends bounded prompts to an AI harness through a capability.

The step calls ``agents.invoke.<harness>:invoke``. An add-on extension that
provides that service runs the prompt. This runtime does not know which
harness runs it.

Retries happen only when the reply does not match the output schema. Transport
and harness failures are not retried. They fail the step at once.
"""

from __future__ import annotations

import json
from typing import Any

from brave_workflows.kernel.brave_workflows_run_event_type import RunEventType
from brave_workflows.workflow.brave_workflows_capability_port import CapabilityPort
from brave_workflows.workflow.brave_workflows_eventing_step_handler import EventingStepHandler
from brave_workflows.workflow.brave_workflows_harness_step_policy import HarnessStepPolicy
from brave_workflows.workflow.brave_workflows_json_reply_parser import JsonReplyParser
from brave_workflows.workflow.brave_workflows_json_schema_validator import JsonSchemaValidator
from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_step_arguments import (
    optional_list,
    optional_number,
    optional_object,
    optional_text,
    required_text,
)
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment
from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_workflows.workflow.brave_workflows_workflow_step_error import WorkflowStepError
from brave_workflows.workflow.brave_workflows_workflow_timeout_error import WorkflowTimeoutError

_CAPABILITY_PREFIX = "agents.invoke."
_CAPABILITY_METHOD = "invoke"
_STATUS_COMPLETED = "completed"
_STATUS_CANCELLED = "cancelled"
_STATUS_TIMED_OUT = "timed_out"


class HarnessStepHandler(EventingStepHandler):
    """Runs one prompt in a harness, with schema-checked corrections.

    Args:
        capability_port: Calls ``agents.invoke.<harness>:invoke``.
        policy: Default harness, timeout, and attempt limit.
        reply_parser: Parses the JSON reply text.
        validator: Checks the parsed reply against the output schema.
    """

    requested_event = RunEventType.AGENT_STARTED.value
    completed_event = RunEventType.AGENT_COMPLETED.value
    failed_event = RunEventType.AGENT_FAILED.value

    def __init__(
        self,
        capability_port: CapabilityPort,
        policy: HarnessStepPolicy,
        reply_parser: JsonReplyParser,
        validator: JsonSchemaValidator,
    ) -> None:
        self._port = capability_port
        self._policy = policy
        self._reply_parser = reply_parser
        self._validator = validator

    @property
    def kind(self) -> OperationKind:
        """Return the harness operation kind."""
        return OperationKind.HARNESS

    def execute(self, call: StepCall, env: StepEnvironment) -> dict[str, Any]:
        """Run the prompt, retrying only on schema mismatch.

        Returns:
            ``{"text": <final text>, "data": <parsed object or None>}``.
        """
        prompt = required_text(call, "prompt")
        schema = (
            optional_object(call, "outputSchema")
            if call.operation.kind is OperationKind.HARNESS or "outputSchema" in call.arguments
            else None
        )
        harness_name = optional_text(call, "harness") or self._policy.default_harness
        attempts_argument = optional_number(call, "maxAttempts")
        max_attempts = self._policy.max_attempts if attempts_argument is None else int(attempts_argument)
        if max_attempts < 1:
            raise WorkflowStepError(f"step '{call.step_name}' maxAttempts must be at least 1")
        errors: list[str] = []
        for attempt in range(1, max_attempts + 1):
            env.budget.spend_ai_attempt()
            arguments = self._build_arguments(call, prompt, schema, errors)
            text = self._invoke(harness_name, arguments, call, env, attempt)
            if schema is None:
                return {"text": text, "data": None}
            data, errors = self._check_reply(text, schema, call, env, attempt)
            if not errors:
                return {"text": text, "data": data}
        summary = "; ".join(errors)
        raise WorkflowStepError(
            f"step '{call.step_name}' produced no valid reply after {max_attempts} attempts: {summary}"
        )

    def _build_arguments(
        self,
        call: StepCall,
        prompt: str,
        schema: dict[str, Any] | None,
        errors: list[str],
    ) -> dict[str, Any]:
        text = prompt
        if schema is not None:
            text += "\n\nReply with JSON only. The JSON must match this JSON Schema:\n" + json.dumps(schema)
        if errors:
            text += "\n\nYour previous reply was invalid: " + "; ".join(errors) + ". Reply again."
        return {
            "prompt": text,
            "timeout_seconds": optional_number(call, "timeoutSeconds") or self._policy.timeout_seconds,
            "model": optional_text(call, "model"),
            "working_directory": optional_text(call, "workingDirectory"),
            "options": optional_object(call, "options"),
            "mcp_servers": optional_list(call, "mcpServers"),
        }

    def _invoke(
        self,
        harness_name: str,
        arguments: dict[str, Any],
        call: StepCall,
        env: StepEnvironment,
        attempt: int,
    ) -> str:
        capability = f"{_CAPABILITY_PREFIX}{harness_name}:{_CAPABILITY_METHOD}"
        source = f"harness.{harness_name}"

        def on_event(event: dict[str, Any]) -> None:
            env.emitter.emit(
                RunEventType.AGENT_OUTPUT.value,
                source,
                call.step_name,
                {"attempt": attempt, "kind": event["kind"], "text": event["text"]},
            )

        request = {
            **arguments,
            "on_event": on_event,
            "cancel_signal": env.cancel_token,
        }
        try:
            outcome = self._port.invoke(capability, request)
        except WorkflowError as error:
            message = f"step '{call.step_name}' harness '{harness_name}' failed: {error}"
            if "fix:" not in str(error):
                message += (
                    f". fix: enable the harness add-on for '{harness_name}' extension, "
                    "or check the harness name in the step."
                )
            raise WorkflowStepError(message) from error
        return self._text_of(outcome, call, harness_name)

    @staticmethod
    def _text_of(outcome: dict[str, Any], call: StepCall, harness_name: str) -> str:
        status = outcome.get("status")
        if status == _STATUS_CANCELLED:
            raise WorkflowCancelledError(f"step '{call.step_name}' was cancelled")
        if status == _STATUS_TIMED_OUT:
            raise WorkflowTimeoutError(
                f"step '{call.step_name}' harness '{harness_name}' timed out: "
                f"{outcome.get('error_message', '')}"
            )
        if status != _STATUS_COMPLETED:
            raise WorkflowStepError(
                f"step '{call.step_name}' harness '{harness_name}' ended with "
                f"{status}: {outcome.get('error_message', '')}"
            )
        return str(outcome.get("text", ""))

    def _check_reply(
        self,
        text: str,
        schema: dict[str, Any],
        call: StepCall,
        env: StepEnvironment,
        attempt: int,
    ) -> tuple[Any, list[str]]:
        try:
            data = self._reply_parser.parse(text)
            errors = self._validator.validate(data, schema)
        except WorkflowStepError as error:
            data, errors = None, [str(error)]
        event_type = RunEventType.VALIDATION_FAILED if errors else RunEventType.VALIDATION_PASSED
        env.emitter.emit(
            event_type.value, "step.harness", call.step_name, {"attempt": attempt, "errors": errors}
        )
        return data, errors
