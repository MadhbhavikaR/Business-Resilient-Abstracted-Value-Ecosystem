"""Model contract for list component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ListComponentModel:
    """Typed list contract values passed across controller/service."""

    region: str = "list-region"
    name: str = "list-component"
