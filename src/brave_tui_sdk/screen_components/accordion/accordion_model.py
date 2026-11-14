"""Model contract for accordion component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AccordionComponentModel:
    """Component model."""

    region: str = "accordion-region"
