"""Model contract for tree-view component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TreeViewComponentModel:
    """Typed tree-view contract values passed across controller/service."""

    region: str = "tree-view-region"
