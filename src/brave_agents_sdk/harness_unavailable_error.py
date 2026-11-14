"""Error raised when a harness executable is missing or cannot start."""

from __future__ import annotations

from brave_agents_sdk.harness_error import HarnessError


class HarnessUnavailableError(HarnessError):
    """Signals that the harness executable is not installed or not runnable."""
