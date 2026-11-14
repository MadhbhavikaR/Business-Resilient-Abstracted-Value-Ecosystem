from __future__ import annotations

import re
from typing import Any


class JsonInterpolator:
    """Resolves `${ .path.to.value }` expressions against workflow scope."""

    _TOKEN_PATTERN = re.compile(r"\$\{([^}]+)\}")

    def render(self, value: Any, scope: dict[str, Any]) -> Any:
        if isinstance(value, str):
            full_match = self._TOKEN_PATTERN.fullmatch(value)
            if full_match:
                return self._resolve_required(scope, full_match.group(1))
            return self._TOKEN_PATTERN.sub(
                lambda match: str(self._resolve_required(scope, match.group(1))),
                value,
            )
        if isinstance(value, dict):
            return {str(key): self.render(item, scope) for key, item in value.items()}
        if isinstance(value, list):
            return [self.render(item, scope) for item in value]
        return value

    def _resolve_required(self, scope: dict[str, Any], expr: str) -> Any:
        value = self._resolve(scope, expr)
        if value is None:
            raise KeyError(f"unknown variable '{expr.strip()}'")
        return value

    def _resolve(self, scope: dict[str, Any], expr: str) -> Any:
        key = expr.strip()
        if key.startswith("."):
            key = key[1:]
        parts = [part for part in key.split(".") if part]
        current: Any = scope
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
                continue
            return None
        return current
