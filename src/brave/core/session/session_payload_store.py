"""Encrypted storage for session payloads, kept in the secret store."""

from __future__ import annotations

from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.session.session_locked_error import SessionLockedError
from brave.core.session.session_payload import SessionPayload

_NAME_PREFIX = "session."


class SessionPayloadStore:
    """Reads and writes session payloads through an unlocked secret store."""

    def __init__(self, secrets: SessionSecretStore) -> None:
        self._secrets = secrets

    @property
    def available(self) -> bool:
        return self._secrets.unlocked

    def save(self, session_id: str, payload: SessionPayload) -> None:
        self._require_unlocked("save session payload")
        self._secrets.set(self._key(session_id), payload.to_json())

    def load(self, session_id: str) -> SessionPayload:
        self._require_unlocked("load session payload")
        key = self._key(session_id)
        if key not in self._secrets:
            return SessionPayload()
        return SessionPayload.from_json(self._secrets.get(key))

    def discard(self, session_id: str) -> None:
        self._require_unlocked("delete session payload")
        key = self._key(session_id)
        if key in self._secrets:
            self._secrets.delete(key)

    def _require_unlocked(self, action: str) -> None:
        if not self._secrets.unlocked:
            raise SessionLockedError(action)

    @staticmethod
    def _key(session_id: str) -> str:
        return f"{_NAME_PREFIX}{session_id}"
