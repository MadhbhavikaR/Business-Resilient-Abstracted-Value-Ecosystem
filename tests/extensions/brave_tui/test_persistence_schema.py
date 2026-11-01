"""Tests for persistence schema serialization module."""

from datetime import datetime, timezone

from tui_state.persistence_schema import PersistenceSchema
from tui_workflows.workflow import STATE_RUNNING, Workflow


class TestPersistenceSchema:
    """Verify persistence schema projection and serialization behavior."""

    def test_calculate_expires_at_clamps_retention_to_one_day(self) -> None:
        schema = PersistenceSchema()

        expires = schema.calculate_expires_at("2026-10-30T00:00:00Z", retention_days=0)

        assert expires == "2026-10-31T00:00:00Z"

    def test_from_workflow_projects_runtime_snapshot(self) -> None:
        schema = PersistenceSchema()
        workflow = Workflow(
            workflow_id="wf-1",
            workflow_type="resource.create",
            command="/resource create",
            status=STATE_RUNNING,
            current_step="validate",
            context={"k": "v"},
            participating_extensions=["ext.resource"],
        )
        now = datetime(2026, 10, 30, 0, 0, tzinfo=timezone.utc)

        record = schema.from_workflow(
            workflow,
            now=now,
            retention_days=2,
            artifact_refs=["artifact://1"],
        )

        assert record.workflow_id == "wf-1"
        assert record.workflow_type == "resource.create"
        assert record.command == "/resource create"
        assert record.status == STATE_RUNNING
        assert record.current_step == "validate"
        assert record.context == {"k": "v"}
        assert record.participating_extensions == ["ext.resource"]
        assert record.artifact_refs == ["artifact://1"]
        assert record.created_at == "2026-10-30T00:00:00Z"
        assert record.updated_at == "2026-10-30T00:00:00Z"
        assert record.expires_at == "2026-11-01T00:00:00Z"
        assert record.schema_version == PersistenceSchema.VERSION

    def test_encode_decode_round_trip_with_optional_defaults(self) -> None:
        schema = PersistenceSchema()
        workflow = Workflow(
            workflow_id="wf-2",
            workflow_type="resource.update",
            command="/resource update",
            context={"nested": {"x": 1}},
        )
        record = schema.from_workflow(
            workflow,
            now=datetime(2026, 10, 30, 1, 2, 3, tzinfo=timezone.utc),
        )

        encoded = schema.encode(record)

        assert isinstance(encoded["context"], str)
        assert isinstance(encoded["participating_extensions"], str)
        assert isinstance(encoded["artifact_refs"], str)

        minimal_row = dict(encoded)
        minimal_row.pop("current_step", None)
        minimal_row["context"] = ""
        minimal_row["participating_extensions"] = ""
        minimal_row["artifact_refs"] = ""
        minimal_row["schema_version"] = None

        decoded = schema.decode(minimal_row)

        assert decoded.current_step is None
        assert decoded.context == {}
        assert decoded.participating_extensions == []
        assert decoded.artifact_refs == []
        assert decoded.schema_version == PersistenceSchema.VERSION
