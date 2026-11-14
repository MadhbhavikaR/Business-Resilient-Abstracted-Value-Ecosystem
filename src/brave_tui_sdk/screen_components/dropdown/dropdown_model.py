"""Model contract for dropdown component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DropdownComponentModel:
    """Typed dropdown contract values passed across controller/service."""

    region: str = "dropdown-region"
    name: str = "dropdown-component"
