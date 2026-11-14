"""JSON Schema checks for extension config.yaml documents."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic

import brave_core_sdk

SCHEMA_PATH: Path = (
    Path(brave_core_sdk.__file__).resolve().parent / "schemas" / "extension-config.schema.json"
)

_DEFAULT_FIX = "Change the value so it matches the config schema."


class ConfigFileChecker:
    """Validate a parsed config.yaml against the SDK-owned JSON Schema."""

    def __init__(self, schema_path: Path = SCHEMA_PATH) -> None:
        """Load the schema from disk."""
        self._schema: dict[str, Any] = json.loads(schema_path.read_text(encoding="utf-8"))

    def check(self, document: object, file_name: str) -> list[Diagnostic]:
        """Return one error diagnostic for each schema violation. An empty file is valid."""
        if document is None:
            document = {}
        validator = Draft202012Validator(self._schema)
        errors = sorted(validator.iter_errors(document), key=lambda item: str(item.path))
        return [self._to_diagnostic(error, file_name) for error in errors]

    def _to_diagnostic(self, error: ValidationError, file_name: str) -> Diagnostic:
        if "propertyNames" in error.relative_schema_path:
            return Diagnostic(
                severity=ERROR,
                file=file_name,
                field=str(error.instance),
                message="config key is not a valid dotted name",
                fix=self._property_names_fix(),
            )
        path = [str(part) for part in error.absolute_path]
        field = ".".join(path) if path else "-"
        fix = (
            "Write the file as 'key: value' lines at the top level."
            if not path and error.validator == "type"
            else _DEFAULT_FIX
        )
        return Diagnostic(
            severity=ERROR,
            file=file_name,
            field=field,
            message=error.message,
            fix=fix,
        )

    def _property_names_fix(self) -> str:
        spec = self._schema.get("propertyNames", {})
        return str(spec.get("description", _DEFAULT_FIX))
