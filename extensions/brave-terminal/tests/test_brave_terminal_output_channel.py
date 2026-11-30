"""TTL publishing and purge on the bus channel."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from brave_core_sdk import Output
from doubles.extensions.brave_terminal.test_brave_terminal_output_channel.fake_bus import FakeBus
from brave_terminal.brave_terminal_output_channel import TERMINAL_CHANNEL, TerminalOutputChannel

NOW = datetime(2030, 1, 1, tzinfo=timezone.utc)


def _output(text: str, age_seconds: float) -> Output:
    return Output(
        type_name="terminal.output",
        payload=text,
        created_at=NOW - timedelta(seconds=age_seconds),
    )


def test_publish_writes_terminal_output_channel() -> None:
    bus = FakeBus()
    channel = TerminalOutputChannel(bus, ttl_seconds=10, clock=lambda: NOW)

    channel.publish("hello", producer="test")

    item = bus.get_channel(TERMINAL_CHANNEL).items[0]
    assert item.payload == "hello"
    assert item.producer == "test"


def test_purge_removes_only_expired_entries_and_keeps_order() -> None:
    bus = FakeBus()
    bus.create_channel(TERMINAL_CHANNEL)
    bus.publish(TERMINAL_CHANNEL, _output("old", age_seconds=11))
    bus.publish(TERMINAL_CHANNEL, _output("first", age_seconds=5))
    bus.publish(TERMINAL_CHANNEL, _output("second", age_seconds=1))
    channel = TerminalOutputChannel(bus, ttl_seconds=10, clock=lambda: NOW)

    removed = channel.purge_expired()

    assert removed == 1
    remaining = [item.payload for item in bus.get_channel(TERMINAL_CHANNEL).items]
    assert remaining == ["first", "second"]


def test_purge_is_noop_when_nothing_expired() -> None:
    bus = FakeBus()
    bus.create_channel(TERMINAL_CHANNEL)
    bus.publish(TERMINAL_CHANNEL, _output("fresh", age_seconds=1))
    channel = TerminalOutputChannel(bus, ttl_seconds=10, clock=lambda: NOW)

    assert channel.purge_expired() == 0
    assert len(bus.get_channel(TERMINAL_CHANNEL).items) == 1
