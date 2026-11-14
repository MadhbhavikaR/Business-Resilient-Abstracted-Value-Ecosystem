"""Highlight rules for the sessions sidebar model."""

from __future__ import annotations

from brave.core.session.session_record import SessionRecord
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_sidebar_model import (
    SessionSidebarModel,
)


def _record(session_id: str, name: str) -> SessionRecord:
    return SessionRecord(
        session_id=session_id,
        name=name,
        cwd="/work",
        created_at="2026-11-03T10:00:00",
        updated_at="2026-11-03T10:00:00",
    )


def test_highlight_follows_new_active_session_on_reload() -> None:
    model = SessionSidebarModel()
    model.load([_record("s-old", "old")], "s-old")
    model.load([_record("s-old", "old"), _record("s-new", "new")], "s-new")

    assert model.selected().session_id == "s-new"


def test_highlight_stays_put_when_active_session_is_unchanged() -> None:
    model = SessionSidebarModel()
    records = [_record("s-a", "a"), _record("s-b", "b")]
    model.load(records, "s-a")
    model.move(1)
    model.load(records, "s-a")

    assert model.selected().session_id == "s-b"
