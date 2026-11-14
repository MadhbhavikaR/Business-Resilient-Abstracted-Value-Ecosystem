"""Model contract for markdown component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MarkdownComponentModel:
    """Component model."""

    region: str = "markdown-region"
