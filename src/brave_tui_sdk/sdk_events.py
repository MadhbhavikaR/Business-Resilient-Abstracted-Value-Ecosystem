"""SDK namespace for event publish/subscribe."""

from __future__ import annotations

from collections.abc import Callable

from brave_tui_sdk.event_envelope import EventEnvelope


class TuiSdkEvents:
    """Event bus helper methods for extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

    def subscribe(
        self,
        event_type: str,
        handler: Callable[[EventEnvelope], object],
    ) -> Callable[[], None]:
        """Subscribe a handler and return an unsubscribe function.

        Args:
            event_type: Event key to listen for.
            handler: Callback receiving each matching ``EventEnvelope``.

        Returns:
            Callable[[], None]: Function that unsubscribes this handler.

        """
        return self._runtime.event_bus.subscribe(event_type, handler)

    async def publish(
        self,
        source_extension: str,
        event_type: str,
        payload: dict[str, object] | None = None,
        workflow_id: str | None = None,
        step_id: str | None = None,
    ) -> None:
        """Publish one typed event into the in-app event bus.

        Args:
            source_extension: Extension that emitted the event.
            event_type: Event key to publish.
            payload: Optional event payload dictionary.
            workflow_id: Optional workflow correlation id.
            step_id: Optional workflow step correlation id.

        """
        await self._runtime.event_bus.publish(
            EventEnvelope.create(
                event_type=event_type,
                source_extension=source_extension,
                workflow_id=workflow_id,
                step_id=step_id,
                payload=dict(payload or {}),
            )
        )
