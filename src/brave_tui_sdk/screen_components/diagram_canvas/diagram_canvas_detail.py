"""Structured detail or child diagram returned by a canvas detail provider."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DiagramCanvasDetail:
    """Detail payload for one selected semantic item."""

    context_id: str
    title: str
    source: str | None = None
    fields: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.context_id.strip():
            raise ValueError("context_id must not be empty. fix: provide a stable context id.")
        if not self.title.strip():
            raise ValueError("title must not be empty. fix: provide a breadcrumb title.")
        if self.source is None and not self.fields:
            raise ValueError(
                "detail must include source or fields. "
                "fix: return a child diagram or inspector fields."
            )
