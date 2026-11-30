"""Factory that builds linked run events for one run."""

from __future__ import annotations

from typing import Any

from brave_workflows.kernel.brave_workflows_clock import Clock
from brave_workflows.kernel.brave_workflows_id_source import IdSource
from brave_workflows.kernel.brave_workflows_run_event import RunEvent


class RunEventFactory:
    """Creates run events that share a run id and link to their cause.

    The correlation id equals the run id. Each event stores the message id
    of the last event it follows, so the chain explains why each event happened.

    Args:
        run_id: Identifier of the run.
        workflow_id: Identifier of the workflow definition.
        clock: Source of event timestamps.
        id_source: Source of event message identifiers.
    """

    def __init__(self, run_id: str, workflow_id: str, clock: Clock, id_source: IdSource) -> None:
        self._run_id = run_id
        self._workflow_id = workflow_id
        self._clock = clock
        self._id_source = id_source
        self._last_message_id: str | None = None

    def create(
        self,
        event_type: str,
        source: str,
        step_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> RunEvent:
        """Create the next event in the chain.

        Args:
            event_type: Wire name of the event type.
            source: Component that emits the event.
            step_id: Step identifier, or None for run-level events.
            payload: Event-specific data.

        Returns:
            The new event. It becomes the cause of the next event.
        """
        event = RunEvent(
            message_id=self._id_source.new_id("msg"),
            run_id=self._run_id,
            workflow_id=self._workflow_id,
            event_type=event_type,
            timestamp=self._clock.now_iso(),
            source=source,
            correlation_id=self._run_id,
            causation_id=self._last_message_id,
            step_id=step_id,
            payload=dict(payload or {}),
        )
        self._last_message_id = event.message_id
        return event
