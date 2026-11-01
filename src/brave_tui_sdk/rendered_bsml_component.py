"""Rendered BSML component payload model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RenderedBsmlComponent:
    """Strictly rendered BSML component payload."""

    tag: str
    text: str
    attrs: dict[str, str]
