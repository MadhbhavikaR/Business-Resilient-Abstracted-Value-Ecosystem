"""Integration tests for the SQLite durable workflow event adapter."""

import time

import pytest

from brave_workflows.workflow.brave_workflows_sqlite_event_port import SQLiteWorkflowEventPort


def _port(tmp_path, **kwargs):
    return SQLiteWorkflowEventPort(
        tmp_path / "events.sqlite3",
        retry_delay_seconds=0.001,
        visibility_timeout_seconds=0.01,
        poll_interval_seconds=0.001,
        **kwargs,
    )


def test_delivery_survives_adapter_restart_and_ack_is_idempotent(tmp_path):
    port = _port(tmp_path)
    subscription = port.subscribe("run-1:0")
    port.publish({"id": "event-1", "type": "ready", "data": {"ok": True}})

    delivery = subscription.receive(timeout_seconds=0.1)

    assert delivery is not None
    assert delivery.delivery_id == "event-1"
    assert delivery.event["data"] == {"ok": True}
    delivery.acknowledge()
    delivery.acknowledge()
    subscription.close()

    restarted = _port(tmp_path)
    resumed = restarted.subscribe("run-1:0")

    assert resumed.receive(timeout_seconds=0.03) is None
    resumed.close()


def test_unacknowledged_delivery_is_redelivered_after_restart(tmp_path):
    port = _port(tmp_path)
    subscription = port.subscribe("run-2:1")
    port.publish({"id": "event-2", "type": "created", "data": {"n": 1}})

    first = subscription.receive(timeout_seconds=0.1)
    assert first is not None
    subscription.close()

    time.sleep(0.02)
    restarted = _port(tmp_path)
    resumed = restarted.subscribe("run-2:1")
    second = resumed.receive(timeout_seconds=0.1)

    assert second is not None
    assert second.delivery_id == first.delivery_id
    assert second.event == first.event
    second.acknowledge()
    resumed.close()


def test_duplicate_publish_is_idempotent_for_each_subscription(tmp_path):
    port = _port(tmp_path)
    subscription = port.subscribe("run-3:0")
    event = {"id": "same-id", "type": "update", "data": {"v": 1}}

    port.publish(event)
    port.publish(event)

    delivery = subscription.receive(timeout_seconds=0.1)
    assert delivery is not None
    assert delivery.delivery_id == "same-id"
    delivery.acknowledge()
    assert subscription.receive(timeout_seconds=0.03) is None
    subscription.close()


def test_rejected_delivery_retries_then_moves_to_dead_letter(tmp_path):
    port = _port(tmp_path, max_delivery_attempts=2)
    subscription = port.subscribe("run-4:0")
    port.publish({"id": "poison", "type": "bad", "data": {}})

    first = subscription.receive(timeout_seconds=0.1)
    assert first is not None
    first.reject()

    time.sleep(0.01)
    second = subscription.receive(timeout_seconds=0.1)
    assert second is not None
    assert second.delivery_id == "poison"
    second.reject()

    assert subscription.receive(timeout_seconds=0.03) is None
    assert port.dead_letters("run-4:0") == [
        pytest.approx(
            {
                "delivery_id": "poison",
                "event": {"id": "poison", "type": "bad", "data": {}},
                "attempts": 2,
                "dead_lettered_at": port.dead_letters("run-4:0")[0]["dead_lettered_at"],
            }
        )
    ]
    subscription.close()


def test_publish_requires_cloud_event_id_and_finite_json(tmp_path):
    port = _port(tmp_path)
    port.subscribe("run-5:0")

    with pytest.raises(ValueError, match="id"):
        port.publish({"type": "missing-id"})
    with pytest.raises(ValueError, match="finite JSON"):
        port.publish({"id": "nan", "data": float("nan")})
