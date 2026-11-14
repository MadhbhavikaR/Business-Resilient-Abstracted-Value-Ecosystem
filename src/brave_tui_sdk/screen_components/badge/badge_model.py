"""Model contract for badge component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BadgeComponentModel:
    """Component model."""

    region: str = "badge-region"
