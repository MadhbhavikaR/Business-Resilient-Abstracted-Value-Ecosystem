"""Draft 2020-12 runtime data-schema validation tests."""

import pytest

from brave_workflows.workflow.brave_workflows_json_schema_validator import JsonSchemaValidator
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


def test_supports_composition_formats_and_object_constraints() -> None:
    validator = JsonSchemaValidator()
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "allOf": [
            {
                "properties": {"name": {"type": "string", "minLength": 3, "pattern": "^[A-Z]"}},
                "required": ["name"],
            },
            {"properties": {"count": {"type": "integer", "minimum": 1}}},
        ],
        "unevaluatedProperties": False,
    }

    assert validator.validate({"name": "BRAVE", "count": 2}, schema) == []
    errors = validator.validate({"name": "br", "count": 0, "extra": True}, schema)

    assert len(errors) == 4
    assert any("minLength" in error or "too short" in error for error in errors)
    assert any("pattern" in error or "does not match" in error for error in errors)
    assert any("minimum" in error or "less than" in error for error in errors)
    assert any("Unevaluated properties" in error for error in errors)


def test_nested_validation_paths_are_stable_json_pointers() -> None:
    validator = JsonSchemaValidator()
    schema = {
        "type": "object",
        "properties": {
            "a/b": {
                "type": "object",
                "properties": {"tilde~key": {"type": "integer"}},
            }
        },
    }

    errors = validator.validate({"a/b": {"tilde~key": "wrong"}}, schema)

    assert len(errors) == 1
    assert errors[0].startswith("$/a~1b/tilde~0key:")


def test_invalid_schema_is_rejected_before_instance_validation() -> None:
    with pytest.raises(WorkflowError, match="invalid JSON Schema"):
        JsonSchemaValidator().validate({"value": "anything"}, {"type": "not-a-json-type"})


def test_non_object_schema_is_rejected() -> None:
    with pytest.raises(WorkflowError, match="must be an object"):
        JsonSchemaValidator().validate({}, ["type", "object"])  # type: ignore[arg-type]


def test_format_keyword_is_asserted() -> None:
    errors = JsonSchemaValidator().validate(
        {"createdAt": "not-a-date"},
        {
            "type": "object",
            "properties": {"createdAt": {"type": "string", "format": "date-time"}},
        },
    )

    assert len(errors) == 1
    assert "date-time" in errors[0]
    assert "not-a-date" in errors[0]
