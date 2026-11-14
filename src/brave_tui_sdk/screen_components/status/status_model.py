"""Model contract for status component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class StatusComponentModel:
    """Typed status contract values passed across controller/service."""

    region: str = "status-region"
