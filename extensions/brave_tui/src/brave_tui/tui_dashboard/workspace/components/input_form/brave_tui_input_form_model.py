"""Screen-local model for input-form popup state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InputFormScreenModel:
    """Input form state passed across screen/controller/service layers."""

    field_count: int = 0
    submit_label: str = ""
    has_required_fields: bool = False
