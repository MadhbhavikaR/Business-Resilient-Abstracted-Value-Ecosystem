"""Framework-level declarative workflow executor."""

from __future__ import annotations

from collections.abc import Callable, Mapping


class WorkflowDslEngine:
    """Runs ordered workflow steps by dispatching declared action handlers."""

    def __init__(
        self,
        workflow: Mapping[str, object],
        action_handlers: Mapping[str, Callable[[object | None, dict[str, object]], None]],
    ) -> None:
        self._workflow = dict(workflow or {})
        self._action_handlers = dict(action_handlers or {})

    def run(
        self,
        app: object | None = None,
        initial_context: Mapping[str, object] | None = None,
    ) -> dict[str, object]:
        steps = self._workflow.get("steps") if isinstance(self._workflow, dict) else None
        if not isinstance(steps, list) or not steps:
            raise ValueError("workflow.yaml must contain non-empty steps")

        context = dict(initial_context or {})

        for step in self._validated_steps(steps):
            action = self._action_for_step(step)
            handler = self._action_handlers.get(action)
            if handler is None:
                raise ValueError(f"unsupported workflow action: {action}")
            handler(app, context)

        return context

    def _validated_steps(self, steps: list[object]) -> list[dict[str, object]]:
        validated: list[dict[str, object]] = []
        for index, step in enumerate(steps):
            if not isinstance(step, dict):
                raise ValueError(f"workflow step at index {index} must be a mapping")
            validated.append(step)
        return validated

    def _action_for_step(self, step: Mapping[str, object]) -> str:
        action = str(step.get("action") or "").strip()
        if not action:
            raise ValueError("workflow step is missing required 'action'")
        return action
