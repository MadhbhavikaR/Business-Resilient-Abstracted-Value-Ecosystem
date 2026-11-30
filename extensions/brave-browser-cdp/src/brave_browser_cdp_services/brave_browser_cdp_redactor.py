"""Remove secrets and values from captured data."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qsl, urlparse

_SECRET_KEY_PARTS = (
    "token",
    "secret",
    "password",
    "passwd",
    "auth",
    "cookie",
    "session",
    "key",
    "credential",
    "signature",
)
_ID_SEGMENT = re.compile(r"^(?:\d+|[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}|(?=.*\d)[A-Za-z0-9_-]{12,})$")
_MAX_DEPTH = 6
_MAX_KEYS = 50


class Redactor:
    """Reduce captured URLs and bodies to paths, key names, and types."""

    @staticmethod
    def is_secret_key(name: str) -> bool:
        """Return whether a JSON or query key looks like a secret."""
        lowered = name.lower()
        return any(part in lowered for part in _SECRET_KEY_PARTS)

    @staticmethod
    def normalize_path(raw: str) -> str:
        """Return the URL path with identifier segments replaced by ``{id}``."""
        path = urlparse(raw).path or "/"
        segments = [("{id}" if _ID_SEGMENT.match(part) else part) for part in path.split("/") if part]
        return "/" + "/".join(segments)

    @staticmethod
    def query_keys(raw: str) -> list[str]:
        """Return the sorted query parameter names. Values are never returned."""
        pairs = parse_qsl(urlparse(raw).query, keep_blank_values=True)
        return sorted({key for key, _ in pairs})

    @classmethod
    def json_shape(cls, value: object, depth: int = 0) -> Any:
        """Return the key names and value types of a JSON value.

        Secret-like keys are replaced by ``redacted``. Scalar values are
        replaced by their type name.
        """
        if depth > _MAX_DEPTH:
            return "..."
        if isinstance(value, dict):
            items = list(value.items())[:_MAX_KEYS]
            return {
                str(key): ("redacted" if cls.is_secret_key(str(key)) else cls.json_shape(item, depth + 1))
                for key, item in items
            }
        if isinstance(value, list):
            return [cls.json_shape(value[0], depth + 1)] if value else []
        if isinstance(value, bool):
            return "boolean"
        if isinstance(value, int | float):
            return "number"
        if isinstance(value, str):
            return "string"
        if value is None:
            return "null"
        return "unknown"
