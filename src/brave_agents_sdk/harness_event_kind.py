"""Kinds of event that a harness emits while it runs."""

from __future__ import annotations

from enum import Enum


class HarnessEventKind(str, Enum):
    """Portable event kinds. Adapters map native events onto these kinds.

    Attributes:
        TEXT_DELTA: A fragment of the answer text.
    """

    TEXT_DELTA = "text_delta"
