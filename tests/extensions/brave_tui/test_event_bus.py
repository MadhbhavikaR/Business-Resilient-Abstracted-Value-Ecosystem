"""Tests for async TUI event bus behavior."""

import asyncio

import pytest

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_events.brave_tui_event_envelope import EventEnvelope


def test_publish_calls_sync_and_async_subscribers_in_registration_order():
    bus = EventBus()
    calls: list[str] = []

    def sync_handler(event):
        calls.append(f"sync:{event.event_type}")

    async def async_handler(event):
        calls.append(f"async:{event.event_type}")

    bus.subscribe("workflow.started", sync_handler)
    bus.subscribe("workflow.started", async_handler)

    envelope = EventEnvelope.create("workflow.started", "tui")
    asyncio.run(bus.publish(envelope))

    assert calls == ["sync:workflow.started", "async:workflow.started"]


def test_subscriber_failure_is_isolated_and_other_subscribers_continue():
    bus = EventBus()
    calls: list[str] = []

    def bad_handler(_event):
        raise RuntimeError("boom")

    def good_handler(_event):
        calls.append("good")

    bus.subscribe("step.entered", bad_handler)
    bus.subscribe("step.entered", good_handler)

    envelope = EventEnvelope.create("step.entered", "tui")
    asyncio.run(bus.publish(envelope))

    assert calls == ["good"]


def test_unsubscribe_removes_handler():
    bus = EventBus()
    calls: list[str] = []

    def handler(_event):
        calls.append("called")

    unsubscribe = bus.subscribe("workflow.completed", handler)
    unsubscribe()

    envelope = EventEnvelope.create("workflow.completed", "tui")
    asyncio.run(bus.publish(envelope))

    assert calls == []


def test_request_reply_correlates_execution_id():
    bus = EventBus()

    async def _scenario() -> None:
        execution_id = "exec-1"

        async def reply_later():
            await asyncio.sleep(0.01)
            await bus.publish(
                EventEnvelope.create(
                    event_type="capability.result",
                    source_extension="ext",
                    execution_id=execution_id,
                    payload={"status": "completed"},
                )
            )

        asyncio.create_task(reply_later())
        reply = await bus.request_reply(
            EventEnvelope.create(
                event_type="capability.requested",
                source_extension="tui",
                execution_id=execution_id,
                payload={"capability": "x"},
            ),
            timeout_seconds=0.2,
        )
        assert reply.execution_id == execution_id
        assert reply.event_type == "capability.result"

    asyncio.run(_scenario())


def test_request_reply_requires_execution_id():
    bus = EventBus()

    async def _scenario() -> None:
        with pytest.raises(ValueError):
            await bus.request_reply(
                EventEnvelope.create(
                    event_type="capability.requested",
                    source_extension="tui",
                    execution_id=None,
                )
            )

    asyncio.run(_scenario())


def test_request_reply_ignores_non_reply_event_type():
    bus = EventBus()

    async def _scenario() -> None:
        execution_id = "exec-2"

        async def publish_non_reply_then_reply():
            await asyncio.sleep(0.01)
            await bus.publish(
                EventEnvelope.create(
                    event_type="workflow.updated",
                    source_extension="ext",
                    execution_id=execution_id,
                )
            )
            await asyncio.sleep(0.01)
            await bus.publish(
                EventEnvelope.create(
                    event_type="capability.result",
                    source_extension="ext",
                    execution_id=execution_id,
                    payload={"status": "completed"},
                )
            )

        asyncio.create_task(publish_non_reply_then_reply())
        reply = await bus.request_reply(
            EventEnvelope.create(
                event_type="capability.requested",
                source_extension="tui",
                execution_id=execution_id,
                payload={"capability": "x"},
            ),
            timeout_seconds=0.2,
        )
        assert reply.event_type == "capability.result"

    asyncio.run(_scenario())
