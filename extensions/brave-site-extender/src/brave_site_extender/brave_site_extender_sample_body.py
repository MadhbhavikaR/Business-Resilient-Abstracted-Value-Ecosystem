"""Build sample JSON values from the type shapes in a capture."""

from __future__ import annotations

from typing import Any

_SCALARS: dict[str, Any] = {
    "string": "",
    "number": 0,
    "boolean": False,
    "null": None,
    "redacted": "",
    "...": None,
}


class SampleBody:
    """Turn a shape tree from ``analysis.yaml`` into a sample JSON value."""

    def from_shape(self, shape: object) -> Any:
        """Return a sample value. Secret fields come back as empty strings."""
        if isinstance(shape, dict):
            return {str(key): self.from_shape(value) for key, value in shape.items()}
        if isinstance(shape, list):
            return [self.from_shape(item) for item in shape]
        if isinstance(shape, str):
            return _SCALARS.get(shape, shape)
        return None
