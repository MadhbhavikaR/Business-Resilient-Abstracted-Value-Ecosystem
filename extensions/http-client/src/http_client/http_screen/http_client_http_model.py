"""HTTP client screen model types."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HttpScreenModel:
    endpoint: str
    method: str
