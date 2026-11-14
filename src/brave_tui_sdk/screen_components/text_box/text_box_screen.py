"""View contract and validation for text_box component."""

from __future__ import annotations

from collections.abc import Mapping


class TextBoxComponentScreen:
    """Validates text_box BSML attributes."""

    _ALLOWED_ATTRIBUTES = frozenset(
        {
            "id",
            "name",
            "value",
            "disabled",
            "required",
            "readonly",
        }
    )

    def allowed_attributes(self) -> frozenset[str]:
        """Return allowed root attributes for ``<textarea>`` text-box contracts."""
        return self._ALLOWED_ATTRIBUTES

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate supported text_box attributes."""
        errors: list[str] = []
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if unknown:
            errors.append(f"unsupported text_box attributes: {', '.join(unknown)}")

        required_value = attrs.get("required", "").strip().lower()
        if required_value and required_value not in {"true", "false"}:
            errors.append("text_box attribute 'required' must be true or false")

        readonly_value = attrs.get("readonly", "").strip().lower()
        if readonly_value and readonly_value not in {"true", "false"}:
            errors.append("text_box attribute 'readonly' must be true or false")

        disabled_value = attrs.get("disabled", "").strip().lower()
        if disabled_value and disabled_value not in {"true", "false"}:
            errors.append("text_box attribute 'disabled' must be true or false")
        return errors
