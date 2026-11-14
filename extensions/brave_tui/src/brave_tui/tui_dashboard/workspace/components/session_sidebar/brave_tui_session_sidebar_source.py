"""Contract the sessions sidebar uses to read and change sessions."""

from __future__ import annotations

from typing import Protocol

from brave.core.session.session_record import SessionRecord


class SessionSidebarSource(Protocol):
    """Each action returns the text to show the user."""

    def records(self) -> list[SessionRecord]: ...

    def current_id(self) -> str | None: ...

    def switch(self, session_id: str) -> str: ...

    def rename(self, session_id: str, new_name: str) -> str: ...

    def delete(self, session_id: str) -> str: ...
