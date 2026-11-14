"""Model contract for tabs component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TabsComponentModel:
    """Typed tabs contract values passed across controller/service."""

    region: str = "tabs-region"
    name: str = "tabs-component"
