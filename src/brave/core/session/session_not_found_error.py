"""Raised when a session reference matches no session."""

from __future__ import annotations

from brave.core.session.session_error import SessionError


class SessionNotFoundError(SessionError):
    """No session matches the given id or name."""
