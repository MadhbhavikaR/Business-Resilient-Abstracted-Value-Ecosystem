"""Model contract for sparkline component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SparklineComponentModel:
    """Typed sparkline contract values passed across controller/service."""

    region: str = "sparkline-region"
