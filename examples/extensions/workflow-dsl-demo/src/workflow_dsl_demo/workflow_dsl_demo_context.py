from __future__ import annotations

from typing import Any


class WorkflowContext:
    """Mutable runtime context for one workflow run."""

    def __init__(self, workflow_id: str, inputs: dict[str, Any]) -> None:
        self.workflow_id = workflow_id
        self.inputs = dict(inputs)
        self.steps: dict[str, Any] = {}

    def scope(self) -> dict[str, Any]:
        return {"workflow": {"id": self.workflow_id}, "inputs": self.inputs, "steps": self.steps}

    def assign_results(self, target_expr: str, value: Any, state_name: str) -> None:
        path = self._parse_path(target_expr)
        if path and path[0] == "steps" and len(path) >= 2:
            self.steps[path[1]] = value
            return
        self.steps[state_name] = value

    def _parse_path(self, target_expr: str) -> list[str]:
        text = target_expr.strip()
        if text.startswith("${") and text.endswith("}"):
            text = text[2:-1].strip()
        if text.startswith("."):
            text = text[1:].strip()
        return [part for part in text.split(".") if part]
