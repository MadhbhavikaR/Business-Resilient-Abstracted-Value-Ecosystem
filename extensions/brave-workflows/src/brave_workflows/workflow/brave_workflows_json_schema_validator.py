"""Validate runtime values against JSON Schema Draft 2020-12.

The workflow document schema and task data schemas both use the 2020-12
vocabulary. Runtime validation delegates to jsonschema rather than maintaining
a partial keyword allow-list that can silently diverge.
"""

from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class JsonSchemaValidator:
    """Return deterministic, actionable validation errors."""

    def validate(self, value: Any, schema: dict[str, Any]) -> list[str]:
        """Validate a JSON value against a Draft 2020-12 schema.

        Invalid schemas are runtime-definition errors and raise WorkflowError.
        Instance errors are returned in stable JSON-Pointer order.
        """
        if not isinstance(schema, dict):
            raise WorkflowError("JSON Schema must be an object")
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as error:
            location = self._pointer(error.absolute_path)
            raise WorkflowError(
                f"invalid JSON Schema at {location}: {error.message}"
            ) from error

        validator = Draft202012Validator(schema)
        errors = sorted(
            validator.iter_errors(value),
            key=lambda error: (
                self._pointer(error.absolute_path),
                error.validator or "",
                error.message,
            ),
        )
        return [
            f"{self._pointer(error.absolute_path)}: {error.message}"
            for error in errors
        ]

    @staticmethod
    def _pointer(path: Any) -> str:
        """Render a deterministic JSON Pointer rooted at '$'."""
        tokens = [
            str(token).replace("~", "~0").replace("/", "~1")
            for token in path
        ]
        return "$" + "".join(f"/{token}" for token in tokens)
