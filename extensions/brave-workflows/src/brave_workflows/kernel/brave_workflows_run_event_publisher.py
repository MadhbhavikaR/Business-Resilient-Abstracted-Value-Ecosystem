"""Observer subject that fans out run events to registered sinks."""

from __future__ import annotations

from brave_workflows.kernel.brave_workflows_run_event import RunEvent
from brave_workflows.kernel.brave_workflows_run_event_sink import RunEventSink


class RunEventPublisher:
    """Delivers each event to every attached sink, in attach order."""

    def __init__(self) -> None:
        self._sinks: list[RunEventSink] = []

    def attach(self, sink: RunEventSink) -> None:
        """Add a sink that receives all later events.

        Args:
            sink: The sink to attach.
        """
        self._sinks.append(sink)

    def publish(self, event: RunEvent) -> None:
        """Deliver one event to all attached sinks.

        Args:
            event: The event to publish.
        """
        for sink in self._sinks:
            sink.accept(event)
