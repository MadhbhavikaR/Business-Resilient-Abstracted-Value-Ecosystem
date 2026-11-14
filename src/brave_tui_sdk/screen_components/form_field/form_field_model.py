"""Model contract for form_field component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FormFieldComponentModel:
    """Component model."""

    region: str = "form_field-region"
