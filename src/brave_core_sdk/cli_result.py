"""Result returned by a CLI command handler."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CliResult:
    """Output of one CLI command.

    Attributes:
        text: Human-readable output printed when ``--json`` is not set.
        data: Structured output printed as JSON when ``--json`` is set.
        exit_code: Process exit code. ``0`` means success.

    """

    text: str
    data: dict[str, object] = field(default_factory=dict)
    exit_code: int = 0
