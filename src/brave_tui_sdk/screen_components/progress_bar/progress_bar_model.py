"""Model contract for progress_bar component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProgressBarComponentModel:
    """Component model."""

    region: str = "progress_bar-region"
