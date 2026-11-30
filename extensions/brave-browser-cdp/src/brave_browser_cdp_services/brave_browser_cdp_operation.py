"""One API operation from an OpenAPI or Swagger spec."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Operation:
    """A spec operation. ``path`` includes the base path and uses ``{name}`` for parameters."""

    method: str
    path: str
    operation_id: str
    summary: str
    response_fields: tuple[str, ...]
