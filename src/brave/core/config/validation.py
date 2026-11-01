"""Schema-based validation of resolved configuration."""

from __future__ import annotations

from typing import Any

from brave.core.config.models import Config
from brave.core.exceptions.config_validation_error import ConfigValidationError


class ConfigSchemaValidator:
    """Validate resolved configuration values against a dotted-key schema."""

    REQUIRED_KEY = "required"
    TYPE_KEY = "type"
    ALLOWED_KEY = "allowed"

    def __call__(self, config: Config, schema: dict[str, dict[str, Any]]) -> None:
        problems: list[str] = []
        for key, rule in schema.items():
            if not isinstance(rule, dict):
                raise ValueError(f"schema entry for '{key}' must be a mapping")

            if not config.has(key):
                if rule.get(self.REQUIRED_KEY, False):
                    problems.append(f"missing required key '{key}'")
                continue

            value = config.get(key)
            expected = rule.get(self.TYPE_KEY)
            if expected is not None and not isinstance(value, expected):
                names = self._expected_type_names(expected)
                problems.append(
                    f"key '{key}': expected {names}, got {type(value).__name__}"
                )

            allowed = rule.get(self.ALLOWED_KEY)
            if allowed is not None and value not in allowed:
                problems.append(
                    f"key '{key}': value {value!r} not in allowed values {list(allowed)!r}"
                )

        if problems:
            raise ConfigValidationError("\n".join(problems))

    def _expected_type_names(self, expected: Any) -> str:
        if isinstance(expected, tuple):
            return ", ".join(item.__name__ for item in expected)
        return expected.__name__


validate_config = ConfigSchemaValidator()
