"""Session use cases shared by the CLI and the TUI."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from brave.core.secrets.home_path import brave_home
from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.session.session_error import SessionError
from brave.core.session.session_index import SessionIndex, utc_now_iso
from brave.core.session.session_locked_error import SessionLockedError
from brave.core.session.session_not_found_error import SessionNotFoundError
from brave.core.session.session_payload import SessionPayload
from brave.core.session.session_payload_store import SessionPayloadStore
from brave.core.session.session_record import SessionRecord

_INDEX_FILE = "sessions.db"
_SESSIONS_DIR = "sessions"


class SessionService:
    """Creates, finds, switches, and stores sessions."""

    def __init__(self, index: SessionIndex, payloads: SessionPayloadStore) -> None:
        self._index = index
        self._payloads = payloads

    @classmethod
    def open(cls, secrets: SessionSecretStore, home: Path | None = None) -> SessionService:
        """Open the session index under ``BRAVE_HOME/sessions``."""
        base = home if home is not None else brave_home()
        index = SessionIndex(base / _SESSIONS_DIR / _INDEX_FILE)
        return cls(index, SessionPayloadStore(secrets))

    @property
    def payloads_available(self) -> bool:
        return self._payloads.available

    def create(self, name: str | None = None, cwd: str | None = None) -> SessionRecord:
        if name is not None and not name.strip():
            raise SessionError("session name is empty. fix: pass a non-empty name")
        resolved_cwd = cwd or os.getcwd()
        if not Path(resolved_cwd).is_dir():
            raise SessionError(
                f"working directory does not exist: {resolved_cwd}. fix: pass an existing directory to --cwd"
            )
        session_id = uuid.uuid4().hex[:12]
        resolved_name = (name or "").strip() or f"session-{session_id[:6]}"
        self._ensure_name_free(resolved_name)
        now = utc_now_iso()
        record = SessionRecord(
            session_id=session_id,
            name=resolved_name,
            cwd=resolved_cwd,
            created_at=now,
            updated_at=now,
        )
        self._index.insert(record)
        return record

    def list(self) -> list[SessionRecord]:
        return self._index.all()

    def resolve(self, ref: str) -> SessionRecord:
        """Find a session by exact id, exact name, or a unique id prefix."""
        needle = ref.strip()
        if not needle:
            raise SessionNotFoundError("session reference is empty. fix: pass a name or id")
        records = self._index.all()
        by_id = [r for r in records if r.session_id == needle]
        if by_id:
            return by_id[0]
        by_name = [r for r in records if r.name == needle]
        if by_name:
            return by_name[0]
        by_prefix = [r for r in records if r.session_id.startswith(needle)]
        if len(by_prefix) == 1:
            return by_prefix[0]
        if len(by_prefix) > 1:
            names = ", ".join(r.session_id for r in by_prefix)
            raise SessionError(
                f"session reference '{needle}' is ambiguous: {names}. "
                "fix: use a longer id or the session name"
            )
        raise SessionNotFoundError(
            f"no session matches '{needle}'. fix: run 'brave session list' to see sessions"
        )

    def rename(self, ref: str, new_name: str) -> SessionRecord:
        record = self.resolve(ref)
        cleaned = new_name.strip()
        if not cleaned:
            raise SessionError("new session name is empty. fix: pass a non-empty name")
        if cleaned != record.name:
            self._ensure_name_free(cleaned)
        self._index.rename(record.session_id, cleaned)
        return self.resolve(record.session_id)

    def delete(self, ref: str) -> SessionRecord:
        """Delete the session and its encrypted payload. The store must be unlocked."""
        record = self.resolve(ref)
        if not self._payloads.available:
            raise SessionLockedError("delete session")
        self._payloads.discard(record.session_id)
        self._index.delete(record.session_id)
        if self._index.active_id() == record.session_id:
            self._index.set_active_id(None)
        return record

    def use(self, ref: str) -> SessionRecord:
        record = self.resolve(ref)
        self._index.set_active_id(record.session_id)
        return record

    def current_id(self) -> str | None:
        return self._index.active_id()

    def current(self) -> SessionRecord | None:
        active = self._index.active_id()
        if active is None:
            return None
        return self._index.get(active)

    def load_payload(self, session_id: str) -> SessionPayload:
        return self._payloads.load(session_id)

    def save_payload(self, session_id: str, payload: SessionPayload, cwd: str | None = None) -> None:
        self._payloads.save(session_id, payload)
        self._index.touch(session_id, cwd=cwd)

    def _ensure_name_free(self, name: str) -> None:
        if any(r.name == name for r in self._index.all()):
            raise SessionError(f"a session named '{name}' already exists. fix: choose another name")
