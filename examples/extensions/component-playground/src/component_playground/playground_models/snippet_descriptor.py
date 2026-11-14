"""One curated snippet showcased in the playground."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SnippetDescriptor:
    """One curated snippet showcased in the TUI demo."""

    key: str
    title: str
    rendered_preview: str
    source_code: str
