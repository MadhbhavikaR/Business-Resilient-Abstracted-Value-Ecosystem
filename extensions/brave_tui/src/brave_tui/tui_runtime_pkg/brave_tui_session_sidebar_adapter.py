"""Adapts the session controller to the sessions sidebar. Reuses the slash-command text."""

from __future__ import annotations

from collections.abc import Callable

from brave.core.session.session_record import SessionRecord
from brave_tui.tui_runtime_pkg.brave_tui_session_commands import DELETE_CONFIRM, SessionCommands
from brave_tui.tui_runtime_pkg.brave_tui_session_controller import SessionController


class SessionSidebarAdapter:
    """Reads sessions from the controller. Changes reuse the slash-command handlers."""

    def __init__(
        self,
        controller_provider: Callable[[], SessionController | None],
        commands: SessionCommands,
    ) -> None:
        self._provider = controller_provider
        self._commands = commands

    def records(self) -> list[SessionRecord]:
        controller = self._provider()
        if controller is None:
            return []
        return controller.service.list()

    def current_id(self) -> str | None:
        controller = self._provider()
        if controller is None:
            return None
        return controller.service.current_id()

    def switch(self, session_id: str) -> str:
        return self._commands.switch(None, [session_id])

    def rename(self, session_id: str, new_name: str) -> str:
        return self._commands.rename(None, [session_id, new_name])

    def delete(self, session_id: str) -> str:
        return self._commands.delete(None, [session_id, DELETE_CONFIRM])
