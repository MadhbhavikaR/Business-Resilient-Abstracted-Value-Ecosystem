from __future__ import annotations

from typing import Any

from brave_core_sdk import ServerlessWorkflowDefinition
from workflow_dsl_demo.workflow_dsl_demo_context import WorkflowContext
from workflow_dsl_demo.workflow_dsl_demo_function_dispatcher import WorkflowFunctionDispatcher
from workflow_dsl_demo.workflow_dsl_demo_json_interpolator import JsonInterpolator


class ServerlessWorkflowRunner:
    """Executes validated Serverless Workflow definitions for BRAVE demo flows."""

    def __init__(self, sdk: object, app: object) -> None:
        self._interpolator = JsonInterpolator()
        self._dispatcher = WorkflowFunctionDispatcher(sdk=sdk, app=app)

    def run(
        self,
        definition: ServerlessWorkflowDefinition,
        runtime_inputs: dict[str, Any] | None = None,
    ) -> WorkflowContext:
        inputs = dict(definition.default_inputs)
        if runtime_inputs:
            inputs.update(runtime_inputs)
        context = WorkflowContext(workflow_id=definition.workflow_id, inputs=inputs)
        functions = self._functions_by_name(definition)
        states = self._states_by_name(definition)

        current_state_name = str(definition.workflow.start or "").strip()
        if not current_state_name:
            raise ValueError(f"workflow '{definition.workflow_id}' has no start state")

        safety_counter = 0
        while current_state_name:
            safety_counter += 1
            if safety_counter > 100:
                raise RuntimeError(f"workflow '{definition.workflow_id}' exceeded 100 state transitions")
            state = states.get(current_state_name)
            if state is None:
                raise ValueError(
                    f"workflow '{definition.workflow_id}' references unknown state '{current_state_name}'"
                )
            self._run_state(state=state, functions=functions, context=context)
            if bool(getattr(state, "end", False)):
                break
            current_state_name = str(getattr(state, "transition", "") or "").strip()
            if not current_state_name:
                break
        return context

    def _functions_by_name(
        self,
        definition: ServerlessWorkflowDefinition,
    ) -> dict[str, Any]:
        mapping: dict[str, Any] = {}
        for function in list(getattr(definition.workflow, "functions", []) or []):
            name = str(getattr(function, "name", "") or "").strip()
            if name:
                mapping[name] = function
        return mapping

    def _states_by_name(
        self,
        definition: ServerlessWorkflowDefinition,
    ) -> dict[str, Any]:
        mapping: dict[str, Any] = {}
        for state in list(getattr(definition.workflow, "states", []) or []):
            name = str(getattr(state, "name", "") or "").strip()
            if name:
                mapping[name] = state
        return mapping

    def _run_state(self, state: Any, functions: dict[str, Any], context: WorkflowContext) -> None:
        state_type = str(getattr(state, "type", "") or "").strip().lower()
        state_name = str(getattr(state, "name", "") or "unknown")
        if state_type != "operation":
            raise ValueError(f"state '{state_name}' has unsupported type '{state_type}'")
        actions = list(getattr(state, "actions", []) or [])
        if not actions:
            raise ValueError(f"state '{state_name}' has no actions")
        for action in actions:
            self._run_action(state_name=state_name, action=action, functions=functions, context=context)

    def _run_action(
        self,
        state_name: str,
        action: Any,
        functions: dict[str, Any],
        context: WorkflowContext,
    ) -> None:
        function_ref = getattr(action, "functionRef", None)
        if function_ref is None:
            raise ValueError(f"state '{state_name}' action has no functionRef")
        function_name = str(getattr(function_ref, "refName", "") or "").strip()
        function = functions.get(function_name)
        if function is None:
            raise ValueError(f"state '{state_name}' references unknown function '{function_name}'")
        operation = str(getattr(function, "operation", "") or "").strip()
        arguments = dict(getattr(function_ref, "arguments", {}) or {})
        rendered_args = self._interpolator.render(arguments, context.scope())
        if not isinstance(rendered_args, dict):
            raise TypeError(f"state '{state_name}' function arguments must resolve to object")
        result = self._dispatcher.execute(
            operation=operation,
            arguments=rendered_args,
            state_name=state_name,
        )
        target = self._results_target(action=action)
        context.assign_results(target_expr=target, value=result, state_name=state_name)

    def _results_target(self, action: Any) -> str:
        data_filter = getattr(action, "actionDataFilter", None)
        if data_filter is None:
            return "${ .steps.last }"
        target = str(getattr(data_filter, "results", "") or "").strip()
        if not target:
            return "${ .steps.last }"
        return target
