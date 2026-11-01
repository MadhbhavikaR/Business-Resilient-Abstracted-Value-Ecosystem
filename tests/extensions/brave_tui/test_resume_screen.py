"""Tests for resume screen keyboard interactions."""

from tui_state.persisted_workflow import PersistedWorkflow
from tui_runtime_pkg.resume_screen import ResumeScreen


def _record(workflow_id: str) -> PersistedWorkflow:
    return PersistedWorkflow(
        workflow_id=workflow_id,
        workflow_type="x",
        command="/x",
        status="INTERRUPTED",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
        expires_at="2026-02-01T00:00:00Z",
        schema_version=1,
    )


def test_resume_screen_moves_selection_and_resumes():
    screen = ResumeScreen([_record("wf-1"), _record("wf-2")])
    screen.open()

    assert screen.handle_key("down") == ("move", None)
    assert screen.selected_index == 1
    assert screen.handle_key("enter") == ("resume", "wf-2")


def test_resume_screen_discard_and_escape_close():
    screen = ResumeScreen([_record("wf-9")])
    screen.open()

    assert screen.handle_key("d") == ("discard", "wf-9")
    assert screen.handle_key("escape") == ("close", None)
    assert screen.is_open is False
