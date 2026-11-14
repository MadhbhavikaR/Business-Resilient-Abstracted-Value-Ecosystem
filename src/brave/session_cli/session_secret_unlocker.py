"""Unlocks the session secret store for payload access from the CLI."""

from __future__ import annotations

import getpass
import os
import sys

from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.session.session_error import SessionError
from brave.core.session.session_locked_error import SessionLockedError

MASTER_KEY_ENV = "BRAVE_MASTER_KEY"


class SessionSecretUnlocker:
    """Unlock the store from ``BRAVE_MASTER_KEY`` or an interactive prompt."""

    def unlock(self, store: SessionSecretStore, action: str) -> None:
        if store.unlocked:
            return
        raw = os.environ.get(MASTER_KEY_ENV, "")
        if raw:
            self._unlock_with(store, raw)
            return
        if sys.stdin.isatty() and sys.stdout.isatty():
            prompted = getpass.getpass("BRAVE master key: ")
            if not prompted:
                raise SessionError("master key prompt cannot be empty")
            self._unlock_with(store, prompted)
            return
        raise SessionLockedError(action)

    @staticmethod
    def _unlock_with(store: SessionSecretStore, raw: str) -> None:
        try:
            if store.needs_master_key_setup():
                store.unlock(raw, confirm_master_key=raw)
            else:
                store.unlock(raw)
        except InvalidSecretStoreError as exc:
            raise SessionError("invalid master key. fix: check BRAVE_MASTER_KEY or retry the prompt") from exc
