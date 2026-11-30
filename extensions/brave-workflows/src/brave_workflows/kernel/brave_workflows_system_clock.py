"""Clock implementation backed by the system UTC time."""

from __future__ import annotations

from datetime import datetime, timezone

from brave_workflows.kernel.brave_workflows_clock import Clock


class SystemClock(Clock):
    """Reads the current UTC time from the operating system."""

    def now_iso(self) -> str:
        """Return the current UTC time as an ISO 8601 string."""
        return datetime.now(timezone.utc).isoformat()
