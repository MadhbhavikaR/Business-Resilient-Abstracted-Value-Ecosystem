"""Base error for session operations."""

from __future__ import annotations


class SessionError(Exception):
    """A session operation failed. The message says how to fix it."""
