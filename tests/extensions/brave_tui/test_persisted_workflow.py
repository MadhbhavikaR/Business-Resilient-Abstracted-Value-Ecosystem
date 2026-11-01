"""Tests for persisted workflow schema contracts."""

from datetime import datetime, timezone

from tui_state.persistence_schema import PersistenceSchema
from tui_workflows.workflow import STATE_INTERRUPTED, Workflow


def test_schema_from_workflow_sets_deterministic_expiry_and_version():
    schema = PersistenceSchema()
    workflow = Workflow(
        workflow_id="wf-1",
        workflow_type="product.create",
        command="/product create",
        status=STATE_INTERRUPTED,
    )
    now = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)

    record = schema.from_workflow(workflow, now=now, retention_days=10)

    assert record.schema_version == PersistenceSchema.VERSION
    assert record.created_at == "2026-01-05T12:00:00Z"
    assert record.expires_at == "2026-01-15T12:00:00Z"


def test_schema_encode_decode_roundtrip_preserves_context_and_refs():
    schema = PersistenceSchema()
    workflow = Workflow(
        workflow_id="wf-1",
        workflow_type="x",
        command="/x",
        status=STATE_INTERRUPTED,
        context={"name": "alpha"},
        participating_extensions=["ext-a"],
    )

    record = schema.from_workflow(
        workflow,
        now=datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc),
        artifact_refs=["art-1"],
    )
    payload = schema.encode(record)
    decoded = schema.decode(payload)

    assert decoded.context == {"name": "alpha"}
    assert decoded.participating_extensions == ["ext-a"]
    assert decoded.artifact_refs == ["art-1"]
