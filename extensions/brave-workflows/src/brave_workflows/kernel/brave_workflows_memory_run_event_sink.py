"""Run event sink that keeps events in memory."""

from __future__ import annotations

from brave_workflows.kernel.brave_workflows_run_event import RunEvent
from brave_workflows.kernel.brave_workflows_run_event_sink import RunEventSink


class MemoryRunEventSink(RunEventSink):
    """Keeps every accepted event in an in-memory list."""

    def __init__(self) -> None:
        self._events: list[RunEvent] = []

    @property
    def events(self) -> list[RunEvent]:
        """Return a copy of the recorded events."""
        return list(self._events)

    def accept(self, event: RunEvent) -> None:
        """Record one event."""
        self._events.append(event)
