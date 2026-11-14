"""Tests for TUI event envelope model."""

from brave_tui.tui_events.brave_tui_event_envelope import EventEnvelope


def test_create_envelope_defaults_schema_and_correlation_fields():
    envelope = EventEnvelope.create(
        event_type="workflow.started",
        source_extension="tui",
        payload={"workflow_id": "wf-1"},
    )
    assert envelope.event_id
    assert envelope.event_type == "workflow.started"
    assert envelope.source_extension == "tui"
    assert envelope.payload == {"workflow_id": "wf-1"}
    assert envelope.schema_version == 1
    assert envelope.workflow_id is None
    assert envelope.step_id is None
    assert envelope.execution_id is None
