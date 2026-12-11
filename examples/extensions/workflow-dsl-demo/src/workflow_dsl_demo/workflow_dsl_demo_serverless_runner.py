from __future__ import annotations

from typing import Any

from brave_core_sdk import ServerlessWorkflowDefinition
from workflow_dsl_demo.workflow_dsl_demo_context import WorkflowContext
from workflow_dsl_demo.workflow_dsl_demo_function_dispatcher import WorkflowFunctionDispatcher
from workflow_dsl_demo.workflow_dsl_demo_json_interpolator import JsonInterpolator


class ServerlessWorkflowRunner:
    """Executes the BRAVE-supported sequential subset of Serverless Workflow 1.0."""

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
        tasks = list(getattr(definition.workflow, "do", []) or [])
        if not tasks:
            raise ValueError(f"workflow '{definition.workflow_id}' has no tasks")

        for item in tasks:
            task_name = str(getattr(item, "name", "") or "").strip()
            task = getattr(item, "task", None)
            operation = str(getattr(task, "call", "") or "").strip()
            then = str(getattr(task, "then", "") or "").strip()
            if then not in {"", "continue", "end"}:
                raise ValueError(
                    f"workflow '{definition.workflow_id}' task '{task_name}' has unsupported "
                    f"then directive '{then}'"
                )
            if not task_name:
                raise ValueError(f"workflow '{definition.workflow_id}' contains an unnamed task")
            if not operation.startswith("brave://"):
                raise ValueError(
                    f"workflow '{definition.workflow_id}' task '{task_name}' uses "
                    f"unsupported call '{operation}'"
                )
            arguments = dict(getattr(task, "with_", {}) or {})
            rendered_args = self._interpolator.render(arguments, context.scope())
            if not isinstance(rendered_args, dict):
                raise TypeError(f"task '{task_name}' arguments must resolve to object")
            result = self._dispatcher.execute(
                operation=operation,
                arguments=rendered_args,
                state_name=task_name,
            )
            output = getattr(task, "output", None)
            if isinstance(output, dict):
                target = str(output.get("as", "") or "").strip()
            else:
                target = str(getattr(output, "as_", "") or "").strip() if output is not None else ""
            context.assign_results(
                target_expr=target or "${ .steps.last }",
                value=result,
                state_name=task_name,
            )
            if then == "end":
                break
        return context
