"""Boolean parsing for brave-http-client configuration values."""

from __future__ import annotations


class HttpBoolValue:
    """Parse boolean-like configuration values."""

    _TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
    _FALSE_VALUES = frozenset({"0", "false", "no", "off"})

    @classmethod
    def coerce(cls, value: object, default: bool, name: str) -> bool:
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in cls._TRUE_VALUES:
                return True
            if normalized in cls._FALSE_VALUES:
                return False
        raise ValueError(f"{name} must be boolean-like, got {value!r}. fix: use true or false")
