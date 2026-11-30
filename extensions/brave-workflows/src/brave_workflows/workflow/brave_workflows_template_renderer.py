"""Renders ``${ .inputs.x }`` and ``${ .steps.x }`` expressions in arguments."""

from __future__ import annotations

import json
import re
from typing import Any

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

_WHOLE_EXPRESSION = re.compile(r"^\s*\$\{\s*(\.[A-Za-z0-9_.\-]+)\s*\}\s*$")
_EMBEDDED_EXPRESSION = re.compile(r"\$\{\s*(\.[A-Za-z0-9_.\-]+)\s*\}")


class TemplateRenderer:
    """Resolves expressions against a scope such as ``{"inputs": ..., "steps": ...}``.

    A string that is one expression keeps the native type of the value.
    An expression inside a longer string is replaced by its text form.
    An unresolved path is an error, never an empty value.
    """

    def render(self, value: Any, scope: dict[str, Any]) -> Any:
        """Return a copy of ``value`` with every expression resolved."""
        if isinstance(value, str):
            return self._render_string(value, scope)
        if isinstance(value, dict):
            return {str(key): self.render(item, scope) for key, item in value.items()}
        if isinstance(value, list):
            return [self.render(item, scope) for item in value]
        return value

    def _render_string(self, text: str, scope: dict[str, Any]) -> Any:
        whole = _WHOLE_EXPRESSION.match(text)
        if whole is not None:
            return self._resolve(whole.group(1), scope)
        return _EMBEDDED_EXPRESSION.sub(
            lambda match: self._as_text(self._resolve(match.group(1), scope)), text
        )

    def _resolve(self, path: str, scope: dict[str, Any]) -> Any:
        current: Any = scope
        for segment in path.lstrip(".").split("."):
            if not isinstance(current, dict) or segment not in current:
                raise WorkflowError(f"unresolved expression: ${{ {path} }}")
            current = current[segment]
        return current

    @staticmethod
    def _as_text(value: Any) -> str:
        if isinstance(value, str):
            return value
        return json.dumps(value, sort_keys=True)
