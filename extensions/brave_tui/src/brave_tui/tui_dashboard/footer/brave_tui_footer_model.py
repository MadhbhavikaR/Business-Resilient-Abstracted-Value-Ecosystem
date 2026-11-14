"""Screen-local model for footer state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FooterScreenModel:
    """Minimal footer state contract."""

    message: str
    key_hints: str
