"""JSON Schema checks for extension manifest documents."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic

import brave_core_sdk

SCHEMA_PATH: Path = (
    Path(brave_core_sdk.__file__).resolve().parent / "schemas" / "extension-manifest.schema.json"
)


class ManifestSchemaChecker:
    """Validate a parsed manifest against the SDK-owned JSON Schema."""

    def __init__(self, schema_path: Path = SCHEMA_PATH) -> None:
        """Load the schema from disk."""
        self._schema: dict[str, Any] = json.loads(schema_path.read_text(encoding="utf-8"))
        self._properties: dict[str, Any] = dict(self._schema.get("properties", {}))

    def check(self, document: object, file_name: str) -> list[Diagnostic]:
        """Return one error diagnostic for each schema violation."""
        validator = Draft202012Validator(self._schema)
        errors = sorted(validator.iter_errors(document), key=lambda item: list(item.path))
        return [self._to_diagnostic(error, document, file_name) for error in errors]

    def _to_diagnostic(self, error: ValidationError, document: object, file_name: str) -> Diagnostic:
        if error.validator == "additionalProperties" and isinstance(document, dict):
            extra = sorted(set(document) - set(self._properties))
            allowed = ", ".join(sorted(self._properties))
            return Diagnostic(
                severity=ERROR,
                file=file_name,
                field=", ".join(extra),
                message="unknown manifest field",
                fix=f"Remove the field or fix its spelling. Allowed fields: {allowed}.",
            )
        if error.validator == "required" and isinstance(document, dict):
            missing = [key for key in error.validator_value if key not in document]
            name = missing[0] if missing else "-"
            return Diagnostic(
                severity=ERROR,
                file=file_name,
                field=name,
                message="required field is missing",
                fix=f"Add '{name}' to {file_name}. {self._describe(name)}",
            )
        path = [str(part) for part in error.absolute_path]
        field = ".".join(path) if path else "-"
        head = path[0] if path else ""
        return Diagnostic(
            severity=ERROR,
            file=file_name,
            field=field,
            message=error.message,
            fix=self._describe(head) or "Change the value so it matches the manifest schema.",
        )

    def _describe(self, field_name: str) -> str:
        spec = self._properties.get(field_name, {})
        return str(spec.get("description", ""))
