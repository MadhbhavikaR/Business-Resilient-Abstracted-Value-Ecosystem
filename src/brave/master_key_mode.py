"""Master-key resolution modes for the BRAVE session secret store."""

from __future__ import annotations

from enum import Enum


class MasterKeyMode(str, Enum):
    """Supported strategies for resolving the BRAVE session master key."""

    AUTO = "auto"
    PROMPT = "prompt"
    ENV = "env"
    MANAGED = "managed"
