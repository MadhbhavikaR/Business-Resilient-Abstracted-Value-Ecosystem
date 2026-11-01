"""Component playground screen model types."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PlaygroundScreenModel:
    selected_component: str
    page_index: int

