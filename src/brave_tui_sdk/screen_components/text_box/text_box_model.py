"""Model contract for text_box component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TextBoxComponentModel:
    """Reusable text_box component model."""

    input_id: str = "text-box-region"
    name: str = "text-box"
    placeholder: str = ""
    value: str = ""
    required: bool = False
    readonly: bool = False
    disabled: bool = False
