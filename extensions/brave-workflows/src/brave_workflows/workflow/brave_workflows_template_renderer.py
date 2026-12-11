"""Evaluates Serverless Workflow runtime expressions with jq."""

from __future__ import annotations

import json
import re
from typing import Any

import jq

from brave_workflows.workflow.brave_workflows_expression_error import WorkflowExpressionError
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

_ROOT_UNSET = object()


class TemplateRenderer:
    """Evaluate `${ ... }` expressions against a JSON-compatible scope.

    Whole-string expressions preserve their JSON type. Expressions embedded
    in text are rendered as compact JSON where necessary. The expression
    language is jq; this deliberately avoids the former path-only regex
    substitution, which could not implement the specification's expression
    semantics.
    """

    def __init__(self, mode: str = "strict", language: str = "jq") -> None:
        if mode not in {"strict", "loose"}:
            raise ValueError("expression mode must be 'strict' or 'loose'")
        if language != "jq":
            raise ValueError(f"unsupported runtime expression language: {language!r}")
        self._mode = mode
        self._language = language

    @classmethod
    def for_workflow(cls, evaluate: Any = None) -> TemplateRenderer:
        """Create a renderer from the workflow's evaluate configuration."""
        if evaluate is None:
            return cls()
        if not isinstance(evaluate, dict):
            raise WorkflowError("workflow evaluate must be an object")
        language = evaluate.get("language", "jq")
        mode = evaluate.get("mode", "strict")
        if not isinstance(language, str) or not isinstance(mode, str):
            raise WorkflowError("workflow evaluate.language and evaluate.mode must be strings")
        try:
            return cls(mode=mode, language=language)
        except ValueError as error:
            raise WorkflowError(str(error)) from error

    def render(
        self,
        value: Any,
        scope: dict[str, Any],
        *,
        root: Any = _ROOT_UNSET,
        available_variables: tuple[str, ...] | None = None,
    ) -> Any:
        """Render values with an optional spec-defined root and variable allow-list."""
        if isinstance(value, str):
            return self._render_string(value, scope, root, available_variables)
        if isinstance(value, dict):
            return {
                str(key): self.render(item, scope, root=root, available_variables=available_variables)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [
                self.render(item, scope, root=root, available_variables=available_variables) for item in value
            ]
        return value

    def _render_string(
        self,
        text: str,
        scope: dict[str, Any],
        root: Any,
        available_variables: tuple[str, ...] | None,
    ) -> Any:
        spans = self._expression_spans(text)
        if not spans:
            if self._mode == "strict":
                return text
            try:
                return self._evaluate(text, scope, root, available_variables)
            except WorkflowError:
                return text
        if len(spans) == 1 and spans[0] == (0, len(text)):
            return self._evaluate(text[2:-1].strip(), scope, root, available_variables)

        pieces: list[str] = []
        cursor = 0
        for start, end in spans:
            pieces.append(text[cursor:start])
            expression = text[start + 2 : end - 1].strip()
            pieces.append(self._as_text(self._evaluate(expression, scope, root, available_variables)))
            cursor = end
        pieces.append(text[cursor:])
        return "".join(pieces)

    def _evaluate(
        self,
        expression: str,
        scope: dict[str, Any],
        root: Any,
        available_variables: tuple[str, ...] | None,
    ) -> Any:
        allowed = set(available_variables) if available_variables is not None else None
        variables = {
            name: value
            for name, value in scope.items()
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) and (allowed is None or name in allowed)
        }
        try:
            results = (
                jq.compile(expression, args=variables)
                .input_value(scope if root is _ROOT_UNSET else root)
                .all()
            )
        except Exception as error:
            raise WorkflowExpressionError(f"invalid runtime expression '{expression}': {error}") from error

        if not results:
            if self._mode == "strict":
                raise WorkflowExpressionError(f"runtime expression '{expression}' produced no result")
            return None
        if len(results) == 1:
            return results[0]
        return results

    @staticmethod
    def _expression_spans(text: str) -> list[tuple[int, int]]:
        """Find balanced `${...}` spans without treating quoted braces as syntax."""
        spans: list[tuple[int, int]] = []
        cursor = 0
        while True:
            start = text.find("${", cursor)
            if start < 0:
                return spans
            index = start + 2
            depth = 0
            quote: str | None = None
            escaped = False
            while index < len(text):
                char = text[index]
                if quote is not None:
                    if escaped:
                        escaped = False
                    elif char == "\\":
                        escaped = True
                    elif char == quote:
                        quote = None
                elif char in {'"', "'"}:
                    quote = char
                elif char == "{":
                    depth += 1
                elif char == "}":
                    if depth == 0:
                        spans.append((start, index + 1))
                        cursor = index + 1
                        break
                    depth -= 1
                index += 1
            else:
                raise WorkflowExpressionError(f"unterminated runtime expression in '{text}'")

    @staticmethod
    def _as_text(value: Any) -> str:
        if isinstance(value, str):
            return value
        return json.dumps(value, separators=(",", ":"), ensure_ascii=False)
