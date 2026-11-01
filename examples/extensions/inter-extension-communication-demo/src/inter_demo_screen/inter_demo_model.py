"""Inter-demo screen model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InterDemoScreenModel:
    path: str
    status: str

