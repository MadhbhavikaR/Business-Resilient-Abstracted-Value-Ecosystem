"""Base error for harness failures that are not a workflow outcome."""

from __future__ import annotations


class HarnessError(RuntimeError):
    """Raised when a harness cannot be used at all."""
