"""Model contract for spinner component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SpinnerComponentModel:
    """Typed spinner contract values passed across controller/service."""

    region: str = "spinner-region"
