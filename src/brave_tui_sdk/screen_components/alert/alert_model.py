"""Model contract for alert component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AlertComponentModel:
    """Typed alert contract values passed across controller/service."""

    region: str = "alert-region"
