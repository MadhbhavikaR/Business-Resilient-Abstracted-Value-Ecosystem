"""Schema-based validation of resolved configuration."""

from __future__ import annotations

from typing import Any

from brave.core.config.models import Config
from brave.core.exceptions.config_validation_error import ConfigValidationError


def validate_config(config: Config, schema: dict[str, dict[str, Any]]) -> None:
    """Validate a resolved config against a dotted-key rule schema.

    ``schema`` maps exact dotted keys to a rule mapping with optional
    entries:
      - "required" (bool, default False): the key must be present
      - "type" (a type or tuple of types): value must pass isinstance
      - "allowed" (iterable): value must be one of the listed values

    Rules only constrain the keys they declare; other keys are ignored.
    All violations are collected and reported together in a single
    ConfigValidationError, one problem per line. A non-mapping schema
    entry is a caller bug and raises ValueError immediately.
    """
    problems: list[str] = []
    for key, rule in schema.items():
        if not isinstance(rule, dict):
            raise ValueError(f"schema entry for '{key}' must be a mapping")
        if not config.has(key):
            if rule.get("required", False):
                problems.append(f"missing required key '{key}'")
            continue
        value = config.get(key)
        expected = rule.get("type")
        if expected is not None and not isinstance(value, expected):
            names = (
                ", ".join(t.__name__ for t in expected)
                if isinstance(expected, tuple)
                else expected.__name__
            )
            problems.append(f"key '{key}': expected {names}, got {type(value).__name__}")
        allowed = rule.get("allowed")
        if allowed is not None and value not in allowed:
            problems.append(f"key '{key}': value {value!r} not in allowed values {list(allowed)!r}")
    if problems:
        raise ConfigValidationError("\n".join(problems))
