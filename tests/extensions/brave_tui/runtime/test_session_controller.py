"""Tests for session autosave, restore, and switching in the TUI session controller."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.session.session_error import SessionError
from brave.core.session.session_locked_error import SessionLockedError
from brave.core.session.session_payload import SessionPayload
from brave.core.session.session_service import SessionService
from brave_core_sdk import SessionStateRegistry
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)
from brave_tui.tui_runtime_pkg.brave_tui_session_controller import SessionController
from doubles.extensions.brave_tui.runtime.fake_shell import FakeShell
from doubles.extensions.brave_tui.runtime.fake_surface import FakeSurface

KEY = b"test-master-key"


def _registry(shell: FakeShell | None = None) -> SessionStateRegistry:
    registry = SessionStateRegistry()
    if shell is not None:
        registry.register(shell)
    return registry


def _service(tmp_path: Path, *, unlocked: bool = True) -> SessionService:
    if unlocked:
        secrets = SessionSecretStore(tmp_path / "secrets.enc", master_key=KEY, allow_managed_key=False)
    else:
        secrets = SessionSecretStore(tmp_path / "secrets.enc", allow_managed_key=False)
    return SessionService.open(secrets, home=tmp_path / "home")


def _block(text: str) -> dict[str, object]:
    return BottomPanelBlock(header=f"> {text}", body=text, footer="[exit code 0]").to_dict()


def test_bottom_panel_block_round_trips_through_dict() -> None:
    block = BottomPanelBlock(
        header="> ls",
        body="a\nb\nc",
        footer="[exit code 0]",
        footer_style="bold green",
        preview_lines=2,
        notice="saved",
        accent="magenta",
    )

    assert BottomPanelBlock.from_dict(block.to_dict()) == block


def test_autosave_creates_session_and_stores_transcript(tmp_path: Path) -> None:
    service = _service(tmp_path)
    controller = SessionController(service, _registry(FakeShell(str(tmp_path))))
    surface = FakeSurface()
    controller.attach(surface)
    surface.blocks = [_block("hello")]

    controller.output_changed()

    current = service.current()
    assert current is not None
    payload = service.load_payload(current.session_id)
    assert payload.state["tui.transcript"]["blocks"] == [_block("hello")]
    assert payload.state["fake.shell"]["cwd"] == str(tmp_path)


def test_command_history_is_kept_and_saved(tmp_path: Path) -> None:
    service = _service(tmp_path)
    controller = SessionController(service, _registry())
    controller.attach(FakeSurface())

    controller.command_submitted("/help")
    controller.command_submitted("/status:threads")

    assert controller.history() == ["/help", "/status:threads"]
    current = service.current()
    assert current is not None
    saved = service.load_payload(current.session_id).state["tui.transcript"]["history"]
    assert saved == ["/help", "/status:threads"]


def test_switch_saves_current_and_restores_target(tmp_path: Path) -> None:
    service = _service(tmp_path)
    shell = FakeShell(str(tmp_path))
    controller = SessionController(service, _registry(shell))
    surface = FakeSurface()
    controller.attach(surface)
    surface.blocks = [_block("first")]
    first = controller.start_new("first")
    surface.blocks = [_block("first-work")]
    controller.start_new("second")
    surface.blocks = [_block("second-work")]

    controller.switch(first.name)

    assert surface.blocks == [_block("first-work")]
    assert service.current() is not None
    assert service.current().name == "first"


def test_restore_reports_missing_folder_and_keeps_session(tmp_path: Path) -> None:
    service = _service(tmp_path)
    shell = FakeShell(str(tmp_path))
    controller = SessionController(service, _registry(shell))
    surface = FakeSurface()
    controller.attach(surface)
    work = controller.start_new("work")
    controller.start_new("other")
    service.save_payload(
        work.session_id,
        SessionPayload(state={"fake.shell": {"cwd": str(tmp_path / "missing"), "env": None}}),
    )

    controller.switch("work")

    assert any("could not restore fake.shell" in message for message in surface.messages)
    assert shell.cwd == str(tmp_path)


def test_new_session_starts_in_current_folder(tmp_path: Path) -> None:
    shell = FakeShell(str(tmp_path))
    controller = SessionController(_service(tmp_path), _registry(shell))
    surface = FakeSurface()
    controller.attach(surface)

    record = controller.start_new("fresh")

    assert record.cwd == str(tmp_path)
    assert shell.cwd == str(tmp_path)
    assert surface.messages == []


def test_switch_new_and_delete_active_are_refused_while_command_runs(tmp_path: Path) -> None:
    service = _service(tmp_path)
    controller = SessionController(service, _registry(FakeShell(str(tmp_path))))
    surface = FakeSurface()
    controller.attach(surface)
    first = controller.start_new("first")
    other = controller.start_new("other")
    surface.command_busy = True

    with pytest.raises(SessionError, match="a !! command is running"):
        controller.switch(first.name)
    with pytest.raises(SessionError, match="a !! command is running"):
        controller.start_new("third")
    with pytest.raises(SessionError, match="a !! command is running"):
        controller.delete(other.name)
    assert service.current_id() == other.session_id
    assert {"first", "other"} <= {record.name for record in service.list()}

    surface.command_busy = False
    controller.switch(first.name)

    assert service.current_id() == first.session_id


def test_delete_of_inactive_session_is_allowed_while_command_runs(tmp_path: Path) -> None:
    service = _service(tmp_path)
    controller = SessionController(service, _registry(FakeShell(str(tmp_path))))
    surface = FakeSurface()
    controller.attach(surface)
    first = controller.start_new("first")
    controller.start_new("other")
    surface.command_busy = True

    controller.delete(first.name)

    assert "first" not in {record.name for record in service.list()}
    assert "other" in {record.name for record in service.list()}


def test_locked_store_blocks_switch_and_shows_one_notice(tmp_path: Path) -> None:
    service = _service(tmp_path, unlocked=False)
    controller = SessionController(service, _registry())
    surface = FakeSurface()
    controller.attach(surface)

    controller.output_changed()
    controller.output_changed()

    assert len(surface.messages) == 1
    assert "BRAVE_MASTER_KEY" in surface.messages[0]
    with pytest.raises(SessionLockedError):
        controller.switch("anything")


def test_running_workflow_saves_to_owner_and_locks_until_finished(tmp_path: Path) -> None:
    service = _service(tmp_path)
    controller = SessionController(service, _registry())
    surface = FakeSurface()
    controller.attach(surface)
    controller.command_submitted("/product create")
    owner = service.current().session_id

    controller.workflow_started("wf-1", "product.create")
    controller.workflow_step("auth")
    assert surface.locked is True

    controller.start_new("other")
    assert surface.locked is True
    assert service.load_payload(owner).state["tui.workflow"] == {
        "workflow_id": "wf-1",
        "workflow_type": "product.create",
        "command": "/product create",
        "step": "auth",
    }

    controller.workflow_finished()
    assert surface.locked is False
    assert "tui.workflow" not in service.load_payload(owner).state


def test_saved_workflow_locks_after_restart_and_cancel_clears_it(tmp_path: Path) -> None:
    service = _service(tmp_path)
    first = SessionController(service, _registry())
    first.attach(FakeSurface())
    first.command_submitted("/product create")
    first.workflow_started("wf-1", "product.create")

    surface = FakeSurface()
    restarted = SessionController(service, _registry())
    restarted.attach(surface)
    assert surface.locked is True

    assert restarted.cancel_workflow() == "saved workflow cleared"
    assert surface.locked is False
    assert "tui.workflow" not in service.load_payload(service.current().session_id).state


def test_cancel_of_running_workflow_only_requests_stop(tmp_path: Path) -> None:
    controller = SessionController(_service(tmp_path), _registry())
    surface = FakeSurface()
    controller.attach(surface)
    controller.command_submitted("/product create")
    controller.workflow_started("wf-1", "product.create")

    assert controller.cancel_workflow().startswith("workflow cancel requested")
    assert controller.workflow_cancel_requested() is True
    assert surface.locked is True


def test_retry_reruns_saved_command_and_clears_lock(tmp_path: Path) -> None:
    service = _service(tmp_path)
    first = SessionController(service, _registry())
    first.attach(FakeSurface())
    first.command_submitted("/product create")
    first.workflow_started("wf-1", "product.create")

    surface = FakeSurface()
    restarted = SessionController(service, _registry())
    restarted.attach(surface)
    ran: list[str] = []

    assert restarted.retry_workflow(ran.append) == "retrying /product create"
    assert ran == ["/product create"]
    assert surface.locked is False


def test_retry_refuses_while_workflow_runs(tmp_path: Path) -> None:
    controller = SessionController(_service(tmp_path), _registry())
    controller.attach(FakeSurface())
    controller.command_submitted("/product create")
    controller.workflow_started("wf-1", "product.create")
    ran: list[str] = []

    assert "still running" in controller.retry_workflow(ran.append)
    assert ran == []


def test_screen_is_saved_and_restored_on_switch(tmp_path: Path) -> None:
    service = _service(tmp_path)
    controller = SessionController(service, _registry())
    surface = FakeSurface()
    controller.attach(surface)
    controller.command_submitted("/notifications")
    controller.screen_changed("notifications")
    first_id = service.current().session_id

    controller.start_new("other")
    assert surface.screens[-1] is None

    controller.switch(first_id)
    assert surface.screens[-1] == "notifications"
