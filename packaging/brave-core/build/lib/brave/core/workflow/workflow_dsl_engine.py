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

        for step in steps:
            if not isinstance(step, dict):
                continue
            action = str(step.get("action") or "").strip()
            if not action:
                continue

            handler = self._action_handlers.get(action)
            if handler is None:
                raise ValueError(f"unsupported workflow action: {action}")
            handler(app, context)

        return context
