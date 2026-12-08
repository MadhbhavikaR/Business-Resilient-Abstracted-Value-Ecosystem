"""Integration tests for the SQLite durable workflow event adapter."""

import time

import pytest

from brave_workflows.workflow.brave_workflows_sqlite_event_port import SQLiteWorkflowEventPort


def _port(tmp_path, **kwargs):
    options = {
        "retry_delay_seconds": 0.001,
        "visibility_timeout_seconds": 0.01,
        "poll_interval_seconds": 0.001,
    }
    options.update(kwargs)
    return SQLiteWorkflowEventPort(tmp_path / "events.sqlite3", **options)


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
    dead_letters = port.dead_letters("run-4:0")
    assert len(dead_letters) == 1
    assert dead_letters[0]["delivery_id"] == "poison"
    assert dead_letters[0]["event"] == {"id": "poison", "type": "bad", "data": {}}
    assert dead_letters[0]["attempts"] == 2
    assert isinstance(dead_letters[0]["dead_lettered_at"], float)
    subscription.close()


def test_publish_requires_cloud_event_id_and_finite_json(tmp_path):
    port = _port(tmp_path)
    port.subscribe("run-5:0")

    with pytest.raises(ValueError, match="id"):
        port.publish({"type": "missing-id"})
    with pytest.raises(ValueError, match="finite JSON"):
        port.publish({"id": "nan", "data": float("nan")})


def test_expired_delivery_cannot_settle_a_newer_lease(tmp_path):
    port = _port(tmp_path, visibility_timeout_seconds=0.01)
    subscription = port.subscribe("run-6:0")
    port.publish({"id": "lease-fence", "type": "ready", "data": {}})

    stale = subscription.receive(timeout_seconds=0.1)
    assert stale is not None
    time.sleep(0.02)
    current = subscription.receive(timeout_seconds=0.1)
    assert current is not None
    assert current.delivery_id == stale.delivery_id

    stale.acknowledge()
    time.sleep(0.02)
    redelivered = subscription.receive(timeout_seconds=0.1)

    assert redelivered is not None
    assert redelivered.delivery_id == current.delivery_id
    redelivered.acknowledge()
    subscription.close()


def test_reusing_event_id_with_different_payload_is_rejected(tmp_path):
    port = _port(tmp_path)
    subscription = port.subscribe("run-7:0")
    port.publish({"id": "stable-id", "type": "created", "data": {"value": 1}})

    with pytest.raises(ValueError, match="reused with a different payload"):
        port.publish({"id": "stable-id", "type": "created", "data": {"value": 2}})

    delivery = subscription.receive(timeout_seconds=0.1)
    assert delivery is not None
    assert delivery.event["data"] == {"value": 1}
    delivery.acknowledge()
    subscription.close()
