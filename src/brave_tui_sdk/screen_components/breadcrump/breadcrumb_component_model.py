"""Model contract for breadcrumb component."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BreadcrumbComponentModel:
    """Component model."""

    region: str = "breadcrumb-region"
