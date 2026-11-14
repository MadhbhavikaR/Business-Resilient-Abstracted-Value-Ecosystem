"""Gate that holds blocking events open until a provider resolves them."""

from __future__ import annotations

import threading
import uuid
from collections.abc import Callable

from brave_core_sdk.blocking_event import BlockingEvent
from brave_core_sdk.output import Output

BLOCKING_REQUESTED = "blocking.requested"
BLOCKING_RESOLVED = "blocking.resolved"
BLOCKING_CHANNEL = "blocking.events"
BLOCKING_GATE_SERVICE = "blocking.gate"
SECRETS_LOCKED_KIND = "secrets.locked"


class BlockingGate:
    """Tracks open blocking events and publishes their lifecycle.

    The gate publishes ``blocking.requested`` and ``blocking.resolved`` outputs
    through the publisher. Any extension can block editing. Only the extension
    that owns the condition resolves it.

    Args:
        publish: Callable that delivers an :class:`Output` to the bus channel.

    """

    def __init__(self, publish: Callable[[Output], None]) -> None:
        """Store the publish callable and start with no open events."""
        self._publish = publish
        self._open: dict[str, BlockingEvent] = {}
        self._lock = threading.Lock()

    def block(self, kind: str, reason: str) -> BlockingEvent:
        """Open a blocking event and publish it."""
        if not kind.strip():
            raise ValueError("kind must be a non-empty string. fix: name the blocking condition")
        event = BlockingEvent(event_id=uuid.uuid4().hex, kind=kind, reason=reason)
        with self._lock:
            self._open[event.event_id] = event
        self._publish(_output(BLOCKING_REQUESTED, event))
        return event

    def resolve(self, event_id: str) -> bool:
        """Close one event. Return False when it was not open."""
        with self._lock:
            event = self._open.pop(event_id, None)
        if event is None:
            return False
        self._publish(_output(BLOCKING_RESOLVED, event))
        return True

    def resolve_kind(self, kind: str) -> int:
        """Close every open event of one kind and return how many closed."""
        with self._lock:
            ids = [event_id for event_id, event in self._open.items() if event.kind == kind]
        return sum(1 for event_id in ids if self.resolve(event_id))

    def is_blocked(self, kind: str | None = None) -> bool:
        """Return True when an event is open, optionally only of one kind."""
        return self.first_open(kind) is not None

    def first_open(self, kind: str | None = None) -> BlockingEvent | None:
        """Return the oldest open event, optionally of one kind."""
        with self._lock:
            for event in self._open.values():
                if kind is None or event.kind == kind:
                    return event
        return None


def _output(type_name: str, event: BlockingEvent) -> Output:
    return Output(
        type_name=type_name,
        payload={"event_id": event.event_id, "kind": event.kind, "reason": event.reason},
        producer="blocking.gate",
    )
