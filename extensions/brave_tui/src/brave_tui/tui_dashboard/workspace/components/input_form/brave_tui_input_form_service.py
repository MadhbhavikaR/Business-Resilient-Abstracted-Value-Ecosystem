"""Business service for schema-driven input-form models."""

from __future__ import annotations


class InputFormService:
    """Encapsulates form-schema business logic."""

    def component_name(self) -> str:
        return "input_form"

    @staticmethod
    def field_count(schema: dict[str, object]) -> int:
        fields = schema.get("fields")
        if not isinstance(fields, list):
            return 0
        return len(fields)

    @staticmethod
    def has_required_fields(schema: dict[str, object]) -> bool:
        fields = schema.get("fields")
        if not isinstance(fields, list):
            return False
        for field in fields:
            if isinstance(field, dict) and bool(field.get("required", False)):
                return True
        return False

    @staticmethod
    def submit_label(schema: dict[str, object], *, default: str = "Submit") -> str:
        raw = str(schema.get("submit_label", default))
        return raw.strip() or default
