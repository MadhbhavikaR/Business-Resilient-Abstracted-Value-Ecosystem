"""TTL-bounded publishing of ``!`` output on the shared bus channel."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from brave_core_sdk import Output

TERMINAL_CHANNEL = "terminal.output"
TERMINAL_OUTPUT_TYPE = "terminal.output"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TerminalOutputChannel:
    """Publishes ``!`` results and drops entries older than the TTL."""

    def __init__(
        self,
        bus: object,
        ttl_seconds: float,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._bus = bus
        self._ttl = timedelta(seconds=ttl_seconds)
        self._clock = clock
        self._bus.create_channel(TERMINAL_CHANNEL)

    def publish(self, text: str, producer: str = "brave-terminal") -> None:
        self._bus.publish(
            TERMINAL_CHANNEL,
            Output(type_name=TERMINAL_OUTPUT_TYPE, payload=text, producer=producer),
        )

    def purge_expired(self) -> int:
        """Remove expired entries and keep the rest in FIFO order.

        Returns:
            int: Number of entries removed.
        """
        channel = self._bus.get_channel(TERMINAL_CHANNEL)
        now = self._clock()
        kept: list[Output] = []
        removed = 0
        while (item := channel.receive()) is not None:
            if now - item.created_at < self._ttl:
                kept.append(item)
            else:
                removed += 1
        for item in kept:
            channel.publish(item)
        return removed
