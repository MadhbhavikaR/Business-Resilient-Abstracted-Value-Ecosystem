"""Session state that can contain sensitive data. Stored encrypted, never in the index."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from brave.core.session.session_error import SessionError


@dataclass(frozen=True)
class SessionPayload:
    """Saved state for one session, grouped by provider key.

    Attributes:
        state: Map of provider key to that provider's JSON-compatible state,
            for example ``{"terminal.shell": {"cwd": "...", "env": {...}}}``.
            The framework does not interpret the contents of each slice.

    """

    state: dict[str, dict[str, Any]] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps({"state": self.state}, sort_keys=True)

    @classmethod
    def from_json(cls, raw: str) -> SessionPayload:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SessionError(f"session payload is not valid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise SessionError("session payload must be a JSON object")
        state = data.get("state")
        if state is None:
            return cls()
        if not isinstance(state, dict):
            raise SessionError("session payload 'state' must be a JSON object")
        return cls(state={str(key): dict(value) for key, value in state.items() if isinstance(value, dict)})
