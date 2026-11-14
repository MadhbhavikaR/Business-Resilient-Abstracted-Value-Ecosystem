"""Unlockable in-process secret store wrapper for interactive login flows."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import time

from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.secrets.home_path import BRAVE_HOME_ENV, brave_home
from brave.core.secrets.secret_store import SecretStore

_HASH_FILE_SUFFIX = ".mkh"
_HASH_KDF = "pbkdf2-sha512"
_HASH_ITERATIONS = 600_000
_HASH_BYTES = 32


class SessionSecretStore:
    """Secret-store proxy that can be unlocked from a runtime login command."""

    def __init__(
        self,
        path: str | Path | None = None,
        *,
        master_key: bytes | None = None,
        allow_managed_key: bool,
    ) -> None:
        if path is None:
            env_home = os.environ.get(BRAVE_HOME_ENV)
            base = Path(env_home).expanduser() if env_home else brave_home()
            path = base / "secrets.enc"
        self._path = Path(path)
        self._allow_managed_key = bool(allow_managed_key)
        self._store: SecretStore | None = None
        self._hash_path = self._path.parent / f"{self._path.stem}{_HASH_FILE_SUFFIX}"
        self._timeout_seconds: float | None = None
        self._expires_at_epoch: float | None = None

        if master_key is not None:
            self._unlock_bytes(bytes(master_key), setup_confirmation=bytes(master_key))
            return
        if self._allow_managed_key:
            self._store = SecretStore(path=self._path, allow_managed_key=True)

    @property
    def path(self) -> Path:
        """Path of the encrypted payload file."""
        return self._path

    @property
    def names(self) -> tuple[str, ...]:
        return self._require_store().names

    @property
    def unlocked(self) -> bool:
        """Whether this session currently has a usable master key."""
        self._apply_expiry_lock()
        return self._store is not None

    @property
    def requires_master_key(self) -> bool:
        """Whether a person must supply the master key.

        ``False`` means the store uses a managed key kept on disk.
        """
        return not self._allow_managed_key

    def configure_session_timeout(self, timeout_seconds: float | None) -> None:
        if timeout_seconds is None:
            self._timeout_seconds = None
            self._expires_at_epoch = None
            return
        self._timeout_seconds = max(1.0, float(timeout_seconds))
        if self._store is not None:
            self._start_session_clock()

    def lock(self) -> None:
        self._store = None
        self._expires_at_epoch = None

    def extend_session(self) -> None:
        if self._store is None:
            raise InvalidSecretStoreError("secret store is locked")
        self._start_session_clock()

    def _start_session_clock(self) -> None:
        """Start the auto-lock timer. Managed-key stores never auto-lock."""
        if self._allow_managed_key or self._timeout_seconds is None:
            return
        self._expires_at_epoch = time.time() + self._timeout_seconds

    def seconds_until_lock(self) -> float | None:
        self._apply_expiry_lock()
        if self._store is None:
            return 0.0
        if self._expires_at_epoch is None:
            return None
        return max(0.0, self._expires_at_epoch - time.time())

    def needs_master_key_setup(self) -> bool:
        """Return whether first-time setup requires key confirmation."""
        return (not self._allow_managed_key) and (not self._hash_path.is_file())

    def unlock(
        self,
        master_key: str | bytes,
        *,
        confirm_master_key: str | bytes | None = None,
    ) -> None:
        """Unlock the backing store using an in-memory master key."""
        raw = self._coerce_key(master_key)
        confirmation = self._coerce_optional_key(confirm_master_key)
        self._unlock_bytes(raw, setup_confirmation=confirmation)

    def __contains__(self, name: object) -> bool:
        return name in self._require_store()

    def __len__(self) -> int:
        return len(self._require_store())

    def get(self, name: str) -> str:
        return self._require_store().get(name)

    def set(self, name: str, value: str) -> None:
        self._require_store().set(name, value)

    def delete(self, name: str) -> None:
        self._require_store().delete(name)

    def seal(self, plaintext: bytes, aad: bytes) -> bytes:
        return self._require_store().seal(plaintext, aad)

    def open_sealed(self, blob: bytes, aad: bytes) -> bytes:
        return self._require_store().open_sealed(blob, aad)

    def _unlock_bytes(self, raw: bytes, setup_confirmation: bytes | None) -> None:
        if self._allow_managed_key and self._store is not None:
            return

        if self._hash_path.is_file():
            if not self._verify_master_key_hash(raw):
                raise InvalidSecretStoreError("invalid master key")
            self._store = SecretStore(path=self._path, master_key=raw, allow_managed_key=False)
            self._start_session_clock()
            return

        if not self._allow_managed_key:
            if setup_confirmation is None:
                raise ValueError("master key setup requires confirmation")
            if setup_confirmation != raw:
                raise ValueError("master key confirmation does not match")
            self._store = SecretStore(path=self._path, master_key=raw, allow_managed_key=False)
            self._write_master_key_hash(raw)
            self._start_session_clock()
            return

        self._store = SecretStore(path=self._path, master_key=raw, allow_managed_key=False)

    def _write_master_key_hash(self, raw: bytes) -> None:
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha512", raw, salt, _HASH_ITERATIONS, dklen=_HASH_BYTES)
        payload = {
            "kdf": _HASH_KDF,
            "iterations": _HASH_ITERATIONS,
            "salt": base64.b64encode(salt).decode("ascii"),
            "digest": base64.b64encode(digest).decode("ascii"),
        }
        self._hash_path.parent.mkdir(parents=True, exist_ok=True)
        self._hash_path.write_text(json.dumps(payload), encoding="utf-8")
        try:
            os.chmod(self._hash_path, 0o600)
        except OSError:
            pass

    def _verify_master_key_hash(self, raw: bytes) -> bool:
        payload = json.loads(self._hash_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise InvalidSecretStoreError("invalid master key hash payload")

        if str(payload.get("kdf")) != _HASH_KDF:
            raise InvalidSecretStoreError("unsupported master key hash format")

        iterations = int(payload.get("iterations", 0))
        if iterations <= 0:
            raise InvalidSecretStoreError("invalid master key hash iteration count")

        salt = base64.b64decode(str(payload.get("salt", "")), validate=True)
        expected = base64.b64decode(str(payload.get("digest", "")), validate=True)
        actual = hashlib.pbkdf2_hmac("sha512", raw, salt, iterations, dklen=len(expected))
        return hmac.compare_digest(actual, expected)

    def _coerce_key(self, master_key: str | bytes) -> bytes:
        raw = master_key.encode("utf-8") if isinstance(master_key, str) else bytes(master_key)
        if not raw:
            raise ValueError("master key must be non-empty")
        return raw

    def _coerce_optional_key(self, key: str | bytes | None) -> bytes | None:
        if key is None:
            return None
        raw = key.encode("utf-8") if isinstance(key, str) else bytes(key)
        if not raw:
            return None
        return raw

    def _require_store(self) -> SecretStore:
        self._apply_expiry_lock()
        if self._store is None:
            raise InvalidSecretStoreError(
                "secret store is locked; provide a master key via /login or CLI prompt"
            )
        return self._store

    def _apply_expiry_lock(self) -> None:
        if self._store is None:
            return
        if self._expires_at_epoch is None:
            return
        if time.time() >= self._expires_at_epoch:
            self.lock()
