"""Slash-command adapter for sessions. Parses arguments and delegates to the session controller."""

from __future__ import annotations

from collections.abc import Callable

from brave.core.session.session_error import SessionError
from brave_tui.tui_runtime_pkg.brave_tui_session_controller import SessionController

UNAVAILABLE = "sessions unavailable: BRAVE secret store is not configured"
USAGE_SWITCH = "usage: /session:switch <id, name, or unique id prefix>"
USAGE_RENAME = "usage: /session:rename <id, name, or unique id prefix> <new name>"
USAGE_DELETE = "usage: /session:delete <id, name, or unique id prefix> confirm"
DELETE_CONFIRM = "confirm"

ControllerAction = Callable[[SessionController], str]


class SessionCommands:
    """Handles the ``/session:*`` commands. Each handler returns the text to show the user."""

    def __init__(self, controller_provider: Callable[[], SessionController | None]) -> None:
        self._provider = controller_provider

    def list_sessions(self, app: object, _args: list[str]) -> str:
        if self._provider() is None:
            return UNAVAILABLE
        opener = getattr(app, "show_session_sidebar", None)
        if not callable(opener):
            return "session list unavailable in this shell"
        opener()
        return "session list open"

    def current(self, _app: object, _args: list[str]) -> str:
        return self._run(self._current_text)

    def new(self, _app: object, args: list[str]) -> str:
        return self._run(lambda controller: self._created_text(controller, " ".join(args) or None))

    def switch(self, _app: object, args: list[str]) -> str:
        if not args:
            return USAGE_SWITCH
        return self._run(lambda controller: self._switched_text(controller, args[0]))

    def rename(self, _app: object, args: list[str]) -> str:
        if len(args) < 2:
            return USAGE_RENAME
        return self._run(lambda controller: self._renamed_text(controller, args[0], " ".join(args[1:])))

    def delete(self, _app: object, args: list[str]) -> str:
        if len(args) != 2 or args[1] != DELETE_CONFIRM:
            return USAGE_DELETE
        return self._run(lambda controller: self._deleted_text(controller, args[0]))

    def _run(self, action: ControllerAction) -> str:
        controller = self._provider()
        if controller is None:
            return UNAVAILABLE
        try:
            return action(controller)
        except SessionError as exc:
            return str(exc)

    @staticmethod
    def _current_text(controller: SessionController) -> str:
        record = controller.service.current()
        if record is None:
            return "no active session. use /session:new [name] to create one"
        return f"active session: {record.name} ({record.session_id})"

    @staticmethod
    def _created_text(controller: SessionController, name: str | None) -> str:
        record = controller.start_new(name)
        return f"started session {record.name} ({record.session_id})"

    @staticmethod
    def _switched_text(controller: SessionController, ref: str) -> str:
        record = controller.switch(ref)
        return f"switched to session {record.name} ({record.session_id})"

    @staticmethod
    def _renamed_text(controller: SessionController, ref: str, new_name: str) -> str:
        record = controller.service.rename(ref, new_name)
        return f"renamed session to {record.name} ({record.session_id})"

    @staticmethod
    def _deleted_text(controller: SessionController, ref: str) -> str:
        record = controller.delete(ref)
        return f"deleted session {record.name} ({record.session_id})"
