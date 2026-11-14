"""Metadata for one session. Holds no secret values."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SessionRecord:
    """Plain metadata shown by ``brave session list``."""

    session_id: str
    name: str
    cwd: str
    created_at: str
    updated_at: str
