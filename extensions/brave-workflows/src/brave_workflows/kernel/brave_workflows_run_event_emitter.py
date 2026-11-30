"""Kernel-facing helper that stamps and publishes events for one run."""

from __future__ import annotations

from typing import Any

from brave_workflows.kernel.brave_workflows_run_event import RunEvent
from brave_workflows.kernel.brave_workflows_run_event_factory import RunEventFactory
from brave_workflows.kernel.brave_workflows_run_event_publisher import RunEventPublisher


class RunEventEmitter:
    """Creates a linked event and publishes it to all sinks in one call.

    Args:
        factory: Creates the linked event records.
        publisher: Delivers the records to the sinks.
    """

    def __init__(self, factory: RunEventFactory, publisher: RunEventPublisher) -> None:
        self._factory = factory
        self._publisher = publisher

    def emit(
        self,
        event_type: str,
        source: str,
        step_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> RunEvent:
        """Create and publish one event. Return it for the caller's use."""
        event = self._factory.create(event_type, source, step_id, payload)
        self._publisher.publish(event)
        return event
