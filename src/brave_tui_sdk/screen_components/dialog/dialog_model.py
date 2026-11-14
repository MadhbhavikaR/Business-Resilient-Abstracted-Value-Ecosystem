"""Model contract for dialog component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DialogComponentModel:
    """Typed dialog contract values passed across controller/service."""

    region: str = "dialog-region"
