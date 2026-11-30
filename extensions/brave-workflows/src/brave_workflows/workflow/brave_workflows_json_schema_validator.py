"""Validates JSON values against a supported subset of JSON Schema.

Supported keywords: type, properties, required, items, enum, and the
annotations title and description. Any other keyword is an error, so an
unsupported rule can never pass silently.
"""

from __future__ import annotations

from typing import Any

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

_ANNOTATIONS = frozenset({"title", "description", "default", "$schema", "$id"})
_SUPPORTED = frozenset({"type", "properties", "required", "items", "enum"}) | _ANNOTATIONS
_TYPE_CHECKS = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "boolean": lambda value: isinstance(value, bool),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
    "null": lambda value: value is None,
}


class JsonSchemaValidator:
    """Returns a list of human-readable errors. An empty list means the value is valid."""

    def validate(self, value: Any, schema: dict[str, Any]) -> list[str]:
        """Check a value against a schema.

        Args:
            value: JSON value to check.
            schema: Schema object written in the supported subset.

        Returns:
            Error messages with JSON-pointer-like paths. Empty when valid.

        Raises:
            WorkflowError: If the schema uses an unsupported keyword.
        """
        return self._check(value, schema, "$")

    def _check(self, value: Any, schema: dict[str, Any], path: str) -> list[str]:
        unsupported = set(schema) - _SUPPORTED
        if unsupported:
            raise WorkflowError(f"unsupported JSON Schema keyword(s): {sorted(unsupported)}")
        errors: list[str] = []
        declared = schema.get("type")
        if declared is not None and not self._matches_type(value, declared):
            errors.append(f"{path}: expected type {declared}")
            return errors
        if "enum" in schema and value not in schema["enum"]:
            errors.append(f"{path}: value not in enum")
        if isinstance(value, dict):
            errors.extend(self._check_object(value, schema, path))
        if isinstance(value, list) and "items" in schema:
            for index, item in enumerate(value):
                errors.extend(self._check(item, schema["items"], f"{path}[{index}]"))
        return errors

    def _check_object(self, value: dict[str, Any], schema: dict[str, Any], path: str) -> list[str]:
        errors: list[str] = []
        for name in schema.get("required", []):
            if name not in value:
                errors.append(f"{path}: missing required property {name}")
        for name, sub_schema in schema.get("properties", {}).items():
            if name in value:
                errors.extend(self._check(value[name], sub_schema, f"{path}.{name}"))
        return errors

    @staticmethod
    def _matches_type(value: Any, declared: Any) -> bool:
        names = declared if isinstance(declared, list) else [declared]
        for name in names:
            check = _TYPE_CHECKS.get(name)
            if check is None:
                raise WorkflowError(f"unsupported JSON Schema type: {name!r}")
            if check(value):
                return True
        return False
