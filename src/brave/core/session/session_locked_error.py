"""Raised when session payloads need the secret store, which is locked."""

from __future__ import annotations

from brave.core.session.session_error import SessionError

UNLOCK_FIX = (
    "fix: export BRAVE_MASTER_KEY='<your master key>' and BRAVE_MASTER_KEY_MODE=env, or unlock the TUI first"
)


class SessionLockedError(SessionError):
    """Session payload access needs an unlocked secret store."""

    def __init__(self, action: str) -> None:
        super().__init__(f"cannot {action}: secret store is locked. {UNLOCK_FIX}")
