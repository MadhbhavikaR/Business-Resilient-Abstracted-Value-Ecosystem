"""Model contract for table component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TableComponentModel:
    """Component model."""

    region: str = "table-region"
