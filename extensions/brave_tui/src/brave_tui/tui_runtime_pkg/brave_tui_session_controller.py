"""Saves the active TUI session and restores it when the user switches sessions."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from brave.core.session.session_error import SessionError
from brave.core.session.session_locked_error import SessionLockedError
from brave.core.session.session_payload import SessionPayload
from brave.core.session.session_record import SessionRecord
from brave.core.session.session_service import SessionService
from brave_core_sdk import SessionStateRegistry
from brave_tui.tui_runtime_pkg.brave_tui_session_surface import SessionSurface

TUI_OWNER = "brave_tui"
RENAME_CURRENT_SESSION_CAPABILITY = "tui.session.rename_current"

TRANSCRIPT_KEY = "tui.transcript"
WORKFLOW_KEY = "tui.workflow"
SCREEN_KEY = "tui.screen"
HISTORY_LIMIT = 200
COMMAND_RUNNING_TEXT = (
    "cannot {action}: a !! command is running. fix: wait for the command to finish, then retry"
)


class SessionController:
    """Autosaves the transcript, command history, screen, workflow, and provider state.

    Each session payload is a map keyed by provider. The TUI owns the
    ``tui.*`` keys. Other state comes from the session state registry.

    A running workflow belongs to the session that was active when it started.
    Its state is written to that session even when the user has switched away.
    A workflow that is running or saved in a session keeps the app locked.
    """

    def __init__(self, service: SessionService, registry: SessionStateRegistry) -> None:
        self._service = service
        self._registry = registry
        self._surface: SessionSurface | None = None
        self._history: list[str] = []
        self._locked_notice_shown = False
        self._last_command: str | None = None
        self._live: dict[str, Any] | None = None
        self._saved_workflow: dict[str, Any] | None = None
        self._screen: str | None = None
        self._restoring = False

    @property
    def service(self) -> SessionService:
        return self._service

    def attach(self, surface: SessionSurface) -> None:
        """Bind the app and restore the active session. Creates one when none is active."""
        self._surface = surface
        current = self._service.current()
        if current is None:
            self._open_fresh(None)
            return
        if not self._service.payloads_available:
            return
        self._apply(self._service.load_payload(current.session_id), current)

    def history(self) -> list[str]:
        return list(self._history)

    def command_submitted(self, raw: str) -> None:
        self._last_command = raw
        self._history.append(raw)
        del self._history[:-HISTORY_LIMIT]
        self.autosave()

    def output_changed(self) -> None:
        self.autosave()

    def screen_changed(self, name: str | None) -> None:
        """Record the open activity page, or None when no page is open."""
        if self._restoring:
            return
        self._screen = name
        self.autosave()

    def workflow_started(self, workflow_id: str, workflow_type: str) -> None:
        self._live = {
            "workflow_id": workflow_id,
            "workflow_type": workflow_type,
            "command": self._last_command,
            "step": None,
            "owner": self._owner_session(),
            "cancel_requested": False,
        }
        self._sync_owner()
        self._refresh_lock()

    def workflow_step(self, step_id: str) -> None:
        if self._live is None:
            return
        self._live["step"] = step_id
        self._sync_owner()

    def workflow_cancel_requested(self) -> bool:
        return bool(self._live is not None and self._live["cancel_requested"])

    def workflow_finished(self) -> None:
        if self._live is not None:
            owner = self._live["owner"]
            self._live = None
            self._write_workflow(owner, None)
        self._refresh_lock()

    def cancel_workflow(self) -> str:
        """Stop a running workflow before its next step, or clear a saved one."""
        if self._live is not None:
            self._live["cancel_requested"] = True
            return "workflow cancel requested; it stops before the next step"
        if self._saved_workflow is not None:
            self._saved_workflow = None
            self.autosave()
            self._refresh_lock()
            return "saved workflow cleared"
        return "no workflow to cancel"

    def retry_workflow(self, run: Callable[[str], None]) -> str:
        """Clear the saved workflow and run the command that started it again.

        The retry starts the command from its first step. It does not resume.
        """
        if self._live is not None:
            return "a workflow is still running; cancel it first"
        if self._saved_workflow is None:
            return "no saved workflow to retry"
        command = self._saved_workflow.get("command")
        self._saved_workflow = None
        self.autosave()
        self._refresh_lock()
        if not command:
            return "saved workflow has no command; cleared"
        run(str(command))
        return f"retrying {command}"

    def autosave(self) -> None:
        """Save the current view to the active session. Creates a session when none is active."""
        if self._surface is None:
            return
        if not self._service.payloads_available:
            self._notify_locked()
            return
        record = self._service.current() or self._create_active()
        state: dict[str, Any] = self._registry.capture()
        state[TRANSCRIPT_KEY] = {
            "blocks": self._surface.snapshot_bottom_panel(),
            "history": list(self._history),
        }
        if self._saved_workflow is not None:
            state[WORKFLOW_KEY] = dict(self._saved_workflow)
        if self._screen is not None:
            state[SCREEN_KEY] = {"name": self._screen}
        payload = SessionPayload(state=state)
        try:
            self._service.save_payload(record.session_id, payload, cwd=self._registry.working_directory())
        except SessionError as exc:
            self._surface.notify(f"session not saved: {exc}")
            return
        self._locked_notice_shown = False

    def switch(self, ref: str) -> SessionRecord:
        """Save the current session, then load the session that ``ref`` names."""
        self._ensure_no_command("switch session")
        if not self._service.payloads_available:
            raise SessionLockedError("switch session")
        self.autosave()
        record = self._service.resolve(ref)
        self._service.use(record.session_id)
        self._apply(self._service.load_payload(record.session_id), record)
        return record

    def start_new(self, name: str | None = None) -> SessionRecord:
        """Save the current session, then open an empty session in the current folder."""
        self._ensure_no_command("create session")
        if not self._service.payloads_available:
            raise SessionLockedError("create session")
        self.autosave()
        return self._open_fresh(name)

    def delete(self, ref: str) -> SessionRecord:
        """Delete a session. Open a new session when the active one is deleted."""
        if not self._service.payloads_available:
            raise SessionLockedError("delete session")
        was_active = self._service.current_id() == self._service.resolve(ref).session_id
        if was_active:
            self._ensure_no_command("delete session")
        record = self._service.delete(ref)
        if was_active:
            self._open_fresh(None)
        return record

    def _ensure_no_command(self, action: str) -> None:
        """Refuse changes to the active session while a ``!!`` command owns the terminal."""
        if self._surface is not None and self._surface.command_running():
            raise SessionError(COMMAND_RUNNING_TEXT.format(action=action))

    def _open_fresh(self, name: str | None) -> SessionRecord:
        record = self._service.create(name=name, cwd=self._current_cwd())
        self._service.use(record.session_id)
        self._apply(SessionPayload(), record)
        return record

    def rename_current(self, new_name: str) -> SessionRecord:
        """Rename the active session. Raises SessionError when no session is active."""
        current = self._service.current()
        if current is None:
            raise SessionError("no active session. fix: create or switch to a session first")
        return self._service.rename(current.session_id, new_name)

    def _create_active(self) -> SessionRecord:
        record = self._service.create()
        self._service.use(record.session_id)
        return record

    def _apply(self, payload: SessionPayload, record: SessionRecord) -> None:
        if self._surface is None:
            return
        transcript = payload.state.get(TRANSCRIPT_KEY, {})
        self._surface.load_bottom_panel(list(transcript.get("blocks") or []))
        self._history = [str(item) for item in transcript.get("history") or []]
        failed = self._registry.restore(payload.state, record.cwd)
        if failed:
            self._surface.notify(f"session '{record.name}': could not restore {', '.join(failed)}")
        self._saved_workflow = _dict_or_none(payload.state.get(WORKFLOW_KEY))
        self._restore_screen(payload.state.get(SCREEN_KEY))
        self._refresh_lock()

    def _restore_screen(self, entry: object) -> None:
        saved = _dict_or_none(entry) or {}
        name = saved.get("name")
        self._screen = str(name) if name else None
        self._restoring = True
        try:
            self._surface.restore_screen(self._screen)  # type: ignore[union-attr]
        finally:
            self._restoring = False

    def _owner_session(self) -> str | None:
        """Return the active session id, creating one when payloads are readable."""
        if not self._service.payloads_available:
            return None
        return (self._service.current() or self._create_active()).session_id

    def _sync_owner(self) -> None:
        if self._live is None:
            return
        snapshot = {
            "workflow_id": self._live["workflow_id"],
            "workflow_type": self._live["workflow_type"],
            "command": self._live["command"],
            "step": self._live["step"],
        }
        self._write_workflow(self._live["owner"], snapshot)

    def _write_workflow(self, owner: str | None, value: dict[str, Any] | None) -> None:
        """Write the workflow state to the owner session, even when it is not active."""
        if owner is None:
            return
        current = self._service.current()
        if current is not None and current.session_id == owner:
            self._saved_workflow = value
            self.autosave()
            return
        if self._surface is None:
            return
        if not self._service.payloads_available:
            self._notify_locked()
            return
        try:
            record = self._service.resolve(owner)
            payload = self._service.load_payload(owner)
            state = dict(payload.state)
            if value is None:
                state.pop(WORKFLOW_KEY, None)
            else:
                state[WORKFLOW_KEY] = value
            self._service.save_payload(owner, SessionPayload(state=state), cwd=record.cwd)
        except SessionError as exc:
            self._surface.notify(f"workflow state not saved: {exc}")

    def _refresh_lock(self) -> None:
        if self._surface is None:
            return
        locked = self._live is not None or self._saved_workflow is not None
        self._surface.set_workflow_locked(locked)

    def _notify_locked(self) -> None:
        if self._surface is None or self._locked_notice_shown:
            return
        self._locked_notice_shown = True
        self._surface.notify(str(SessionLockedError("save session")))

    def _current_cwd(self) -> str | None:
        return self._registry.working_directory()


def _dict_or_none(value: object) -> dict[str, Any] | None:
    if isinstance(value, dict) and value:
        return dict(value)
    return None
