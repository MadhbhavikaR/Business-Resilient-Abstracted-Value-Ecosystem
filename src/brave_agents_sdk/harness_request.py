"""Portable request sent to any harness."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class HarnessRequest:
    """One prompt to run in a harness.

    Attributes:
        prompt: Full prompt text.
        model: Model name, or None to use the harness default.
        output_schema: JSON Schema the final answer must satisfy, or None.
        timeout_seconds: Wall-clock limit for the invocation.
        working_directory: Directory the harness runs in, or None.
        options: Harness-specific options. Only the matching adapter reads them.
    """

    prompt: str
    timeout_seconds: float
    model: str | None = None
    output_schema: dict[str, Any] | None = None
    working_directory: Path | None = None
    options: dict[str, Any] | None = None
