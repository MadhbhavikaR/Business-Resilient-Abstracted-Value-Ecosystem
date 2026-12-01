"""Tests for the /session:* slash adapter and the sessions sidebar selection model."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.session.session_error import SessionError
from brave.core.session.session_record import SessionRecord
from brave.core.session.session_service import SessionService
from brave_core_sdk import SessionStateRegistry
from brave_tui.tui_runtime_pkg.brave_tui_session_commands import (
    DELETE_CONFIRM,
    UNAVAILABLE,
    USAGE_DELETE,
    USAGE_RENAME,
    USAGE_SWITCH,
    SessionCommands,
)
from brave_tui.tui_runtime_pkg.brave_tui_session_controller import SessionController
from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_sidebar_model import (
    SessionSidebarModel,
)
from doubles.extensions.brave_tui.runtime.sidebar_app import _SidebarApp
from doubles.extensions.brave_tui.runtime.surface import _Surface

KEY = b"test-master-key"


def _controller(tmp_path: Path) -> SessionController:
    secrets = SessionSecretStore(tmp_path / "secrets.enc", master_key=KEY, allow_managed_key=False)
    service = SessionService.open(secrets, home=tmp_path / "home")
    controller = SessionController(service, SessionStateRegistry())
    controller.attach(_Surface())
    return controller


def _commands(controller: SessionController | None) -> SessionCommands:
    return SessionCommands(lambda: controller)


def test_commands_report_unavailable_without_controller() -> None:
    commands = _commands(None)

    assert commands.list_sessions(_SidebarApp(), []) == UNAVAILABLE


def test_list_opens_sidebar_and_new_session_is_listed(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    commands = _commands(controller)
    app = _SidebarApp()

    assert commands.list_sessions(app, []) == "session list open"
    assert app.opened == 1

    created = commands.new(None, ["build", "notes"])

    assert created.startswith("started session build notes")
    assert "build notes" in [record.name for record in controller.service.list()]
    assert commands.current(None, []).startswith("active session: build notes")


def test_switch_requires_reference(tmp_path: Path) -> None:
    commands = _commands(_controller(tmp_path))

    assert commands.switch(None, []) == USAGE_SWITCH


def test_rename_validates_arguments_and_renames(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    commands = _commands(controller)
    commands.new(None, ["draft"])

    assert commands.rename(None, ["draft"]) == USAGE_RENAME
    assert commands.rename(None, ["draft", "final", "copy"]).startswith("renamed session to final copy")


def test_delete_requires_explicit_confirm(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    commands = _commands(controller)
    commands.new(None, ["temp"])

    assert commands.delete(None, ["temp"]) == USAGE_DELETE
    assert commands.delete(None, ["temp", "yes"]) == USAGE_DELETE
    assert "temp" in [record.name for record in controller.service.list()]

    assert commands.delete(None, ["temp", DELETE_CONFIRM]).startswith("deleted session temp")
    assert "temp" not in [record.name for record in controller.service.list()]


def test_service_errors_are_returned_as_text(tmp_path: Path) -> None:
    commands = _commands(_controller(tmp_path))

    message = commands.switch(None, ["does-not-exist"])

    assert "does-not-exist" in message


def test_list_reports_missing_app_hook(tmp_path: Path) -> None:
    commands = _commands(_controller(tmp_path))

    assert commands.list_sessions(object(), []) == "session list unavailable in this shell"


def _record(session_id: str, name: str) -> SessionRecord:
    return SessionRecord(
        session_id=session_id,
        name=name,
        cwd="/workspace",
        created_at="2099-01-01T00:00:00Z",
        updated_at="2099-01-01T00:00:00Z",
    )


def test_sidebar_model_puts_active_first_then_newest_and_starts_on_current_session() -> None:
    model = SessionSidebarModel()
    older = _record("a", "one")
    newer = SessionRecord(
        session_id="b",
        name="two",
        cwd="/workspace",
        created_at="2099-01-01T00:00:00Z",
        updated_at="2099-06-01T00:00:00Z",
    )
    model.load([older, newer], current_id="a")

    assert [record.session_id for record in model.records()] == ["a", "b"]
    assert model.selected_index == 0
    assert model.selected() == older
    assert model.is_current(older) is True
    assert model.is_current(newer) is False


def test_sidebar_model_clamps_moves() -> None:
    records = [_record("a", "one"), _record("b", "two"), _record("c", "three")]
    model = SessionSidebarModel()
    model.load(records, current_id=None)

    model.move(10)
    assert model.selected() == records[2]
    model.move(-10)
    assert model.selected() == records[0]


def test_sidebar_model_defaults_to_first_row_without_current_session() -> None:
    model = SessionSidebarModel()
    model.load([_record("a", "one")], current_id=None)

    assert model.selected_index == 0


def test_sidebar_model_handles_empty_list() -> None:
    model = SessionSidebarModel()
    model.load([], current_id=None)

    model.move(1)

    assert model.selected() is None
    assert model.records() == []


def test_sidebar_model_keeps_highlight_on_same_session_after_reload() -> None:
    model = SessionSidebarModel()
    model.load([_record("a", "one"), _record("b", "two")], current_id=None)
    model.select_session("b")

    model.load([_record("a", "one"), _record("b", "two")], current_id=None)

    assert model.selected() is not None
    assert model.selected().session_id == "b"


def test_sidebar_model_search_matches_name_id_or_folder_case_insensitively() -> None:
    records = [
        SessionRecord(
            session_id="s-1",
            name="Payments",
            cwd="/work/api",
            created_at="2026-11-03T10:00:00",
            updated_at="2026-11-03T11:00:00",
        ),
        SessionRecord(
            session_id="s-2",
            name="docs",
            cwd="/docs",
            created_at="2026-11-03T10:00:00",
            updated_at="2026-11-03T11:00:00",
        ),
    ]
    model = SessionSidebarModel()
    model.load(records, current_id=None)

    model.set_query("  PAY ")
    assert [record.name for record in model.records()] == ["Payments"]
    assert model.total == 2

    model.set_query("S-2")
    assert [record.name for record in model.records()] == ["docs"]

    model.set_query("/WORK")
    assert [record.name for record in model.records()] == ["Payments"]

    model.set_query("nothing")
    assert model.records() == []
    assert model.selected() is None


def test_sidebar_model_changed_query_resets_highlight_to_top() -> None:
    records = [_record("a", "one"), _record("b", "two")]
    model = SessionSidebarModel()
    model.load(records, current_id="a")
    model.move(1)
    assert model.selected_index == 1

    model.set_query("o")
    assert model.selected_index == 0


def test_deleting_active_session_opens_a_new_active_session(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    commands = _commands(controller)
    commands.new(None, ["temp"])
    active_before = controller.service.current_id()

    assert commands.delete(None, ["temp", DELETE_CONFIRM]).startswith("deleted session temp")

    current = controller.service.current()
    assert current is not None
    assert current.session_id != active_before
    assert current.name != "temp"


def test_deleting_inactive_session_keeps_active_session(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    commands = _commands(controller)
    commands.new(None, ["keep"])
    commands.new(None, ["temp"])
    commands.switch(None, ["keep"])
    keep_id = controller.service.current_id()

    commands.delete(None, ["temp", DELETE_CONFIRM])

    assert controller.service.current_id() == keep_id


def test_rename_current_session_capability_renames_active_session(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    commands = _commands(controller)
    commands.new(None, ["draft"])
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    runtime._session_controller = controller

    result = runtime.extension_sdk().capabilities.invoke("tui.session.rename_current", {"name": "final"})

    assert result["name"] == "final"
    assert controller.service.current() is not None
    assert controller.service.current().name == "final"


def test_rename_current_session_capability_rejects_empty_name(tmp_path: Path) -> None:
    controller = _controller(tmp_path)
    _commands(controller).new(None, ["draft"])
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    runtime._session_controller = controller

    with pytest.raises(SessionError):
        runtime.extension_sdk().capabilities.invoke("tui.session.rename_current", {"name": " "})


def test_rename_current_session_capability_fails_without_active_session(tmp_path: Path) -> None:
    secrets = SessionSecretStore(tmp_path / "secrets.enc", master_key=KEY, allow_managed_key=False)
    service = SessionService.open(secrets, home=tmp_path / "home")
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    runtime._session_controller = SessionController(service, SessionStateRegistry())

    with pytest.raises(SessionError, match="no active session"):
        runtime.extension_sdk().capabilities.invoke("tui.session.rename_current", {"name": "x"})


def test_attach_creates_active_session_when_none_is_active(tmp_path: Path) -> None:
    controller = _controller(tmp_path)

    current = controller.service.current()
    assert current is not None
    assert current.name.startswith("session-")

    controller.service.delete(current.session_id)
    controller.attach(_Surface())

    fresh = controller.service.current()
    assert fresh is not None
    assert fresh.session_id != current.session_id
