"""Error raised when a harness sends data that breaks the protocol."""

from __future__ import annotations

from brave_agents_sdk.harness_error import HarnessError


class HarnessProtocolError(HarnessError):
    """Signals a malformed record from a harness, such as invalid JSON."""
