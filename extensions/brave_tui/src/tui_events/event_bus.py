"""Async publish/subscribe bus for the TUI runtime."""

from __future__ import annotations

import asyncio
import inspect
import logging
from collections.abc import Awaitable, Callable

from tui_events.event_envelope import EventEnvelope

Handler = Callable[[EventEnvelope], object | Awaitable[object]]


class EventBus:
    """In-process typed event bus with subscriber-failure isolation."""

    def __init__(self) -> None:
        self._log = logging.getLogger(__name__)
        self._subscribers: dict[str, list[Handler]] = {}
        self._reply_waiters: dict[str, tuple[str, str | None, asyncio.Future[EventEnvelope]]] = {}

    def subscribe(self, event_type: str, handler: Handler) -> Callable[[], None]:
        """Subscribe a handler to an event type and return an unsubscribe hook."""
        handlers = self._subscribers.setdefault(event_type, [])
        handlers.append(handler)

        def _unsubscribe() -> None:
            current = self._subscribers.get(event_type, [])
            if handler in current:
                current.remove(handler)
            if not current and event_type in self._subscribers:
                del self._subscribers[event_type]

        return _unsubscribe

    async def publish(self, event: EventEnvelope) -> None:
        """Publish an envelope and isolate subscriber exceptions."""
        handlers = list(self._subscribers.get(event.event_type, []))
        handlers.extend(self._subscribers.get("*", []))
        for handler in handlers:
            try:
                result = handler(event)
                if inspect.isawaitable(result):
                    await result
            except Exception:  # noqa: BLE001 - deliberate isolation boundary
                self._log.exception("event subscriber failed for %s", event.event_type)
        execution_id = event.execution_id
        if execution_id and execution_id in self._reply_waiters:
            request_event_id, expected_event_type, waiter = self._reply_waiters[execution_id]
            matches_expected_type = (
                expected_event_type is None or event.event_type == expected_event_type
            )
            if event.event_id != request_event_id and matches_expected_type and not waiter.done():
                self._reply_waiters.pop(execution_id, None)
                waiter.set_result(event)

    async def request_reply(
        self,
        request: EventEnvelope,
        timeout_seconds: float = 30.0,
    ) -> EventEnvelope:
        """Publish a request and await a reply correlated by execution_id."""
        if not request.execution_id:
            raise ValueError("request execution_id is required for request/reply")
        loop = asyncio.get_running_loop()
        waiter: asyncio.Future[EventEnvelope] = loop.create_future()
        expected_reply_event_type = (
            "capability.result" if request.event_type == "capability.requested" else None
        )
        self._reply_waiters[request.execution_id] = (
            request.event_id,
            expected_reply_event_type,
            waiter,
        )
        await self.publish(request)
        try:
            return await asyncio.wait_for(waiter, timeout_seconds)
        finally:
            self._reply_waiters.pop(request.execution_id, None)
