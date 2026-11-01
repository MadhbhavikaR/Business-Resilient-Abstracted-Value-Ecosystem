"""Encrypted key-value store for tokens and client credentials."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import tempfile
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from brave.core.exceptions.invalid_secret_store_error import (
    InvalidSecretStoreError,
)
from brave.core.exceptions.secret_not_found_error import SecretNotFoundError
from brave.core.secrets.home_path import BRAVE_HOME_ENV, brave_home

log = logging.getLogger(__name__)

MAGIC = b"BRAVESEC1"
SALT_LENGTH = 16
NONCE_LENGTH = 12
KEY_FILE_SUFFIX = ".key"
PBKDF2_ITERATIONS = 480_000
AAD = b"brave-secret-store:v1"


def _derive_key(master: bytes, salt: bytes) -> bytes:
    """Derive the 32-byte AES key for one save from master + fresh salt."""
    return hashlib.pbkdf2_hmac("sha256", master, salt, PBKDF2_ITERATIONS)


class SecretStore:
    """Encrypted on-disk store of string secrets (tokens, credentials).

    File layout is ``MAGIC || salt(16) || nonce(12) || ciphertext`` where the
    ciphertext is AES-256-GCM over a JSON object mapping secret names to
    string values. Every save uses fresh random salt and nonce; the master key
    derives via PBKDF2-HMAC-SHA256 (480,000 iterations) from either an
    explicitly supplied ``master_key`` or one managed in a sibling
    ``<stem>.key`` file (when ``allow_managed_key`` is true). The store
    directory is kept at mode 700 and written files at mode 600; saves are
    atomic (temp + replace). With no explicit path the default target is
    ``$BRAVE_HOME/secrets.enc`` or, without that variable, ``~/.brave/secrets.enc``.
    """

    def __init__(
        self,
        path: str | Path | None = None,
        master_key: bytes | None = None,
        allow_managed_key: bool = True,
    ) -> None:
        if master_key is not None and (
            not isinstance(master_key, (bytes, bytearray)) or not bytes(master_key)
        ):
            raise ValueError("master_key must be a non-empty byte string")
        if path is None:
            env_home = os.environ.get(BRAVE_HOME_ENV)
            base = Path(env_home).expanduser() if env_home else brave_home()
            path = base / "secrets.enc"
        self._path = Path(path)
        _prepare_dir(self._path.parent)
        key_file = self._path.parent / (self._path.stem + KEY_FILE_SUFFIX)
        if master_key is None:
            if not allow_managed_key:
                raise ValueError("master key is required when managed keys are disabled")
            if not key_file.is_file():
                _write_managed_key(key_file)
                log.warning("generated new managed master key at '%s'", key_file)
            self._master_key = key_file.read_bytes()
        else:
            self._master_key = bytes(master_key)
        if self._path.is_file():
            try:
                os.chmod(self._path, 0o600)
            except OSError:
                pass
            self._secrets = self._load()
        else:
            self._secrets = {}
        log.debug("secret store '%s' ready (%d secrets)", self._path, len(self._secrets))

    @property
    def path(self) -> Path:
        """File holding the encrypted payload."""
        return self._path

    @property
    def names(self) -> tuple[str, ...]:
        """Stored secret names in insertion order."""
        return tuple(self._secrets)

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self._secrets

    def __len__(self) -> int:
        return len(self._secrets)

    def get(self, name: str) -> str:
        """Return the stored value; raise SecretNotFoundError when absent."""
        try:
            return self._secrets[name]
        except KeyError:
            raise SecretNotFoundError(f"secret '{name}' is not stored") from None

    def set(self, name: str, value: str) -> None:
        """Store ``value`` under ``name`` and persist the whole file atomically."""
        if not isinstance(name, str) or not name:
            raise ValueError("secret names must be non-empty strings")
        if not isinstance(value, str):
            raise TypeError(f"secret values must be strings (got {type(value).__name__})")
        self._secrets[name] = value
        self._save()
        log.debug("stored secret '%s' in '%s'", name, self._path)

    def delete(self, name: str) -> None:
        """Remove ``name`` from the store and persist atomically."""
        try:
            del self._secrets[name]
        except KeyError:
            raise SecretNotFoundError(f"secret '{name}' is not stored") from None
        self._save()
        log.debug("deleted secret '%s' from '%s'", name, self._path)

    def _load(self) -> dict[str, str]:
        blob = self._path.read_bytes()
        header_len = len(MAGIC) + SALT_LENGTH + NONCE_LENGTH
        if not blob.startswith(MAGIC):
            raise InvalidSecretStoreError(f"invalid secrets file '{self._path}': bad magic")
        if len(blob) < header_len + 16:
            raise InvalidSecretStoreError(f"invalid secrets file '{self.path}': truncated payload")
        salt = blob[len(MAGIC) : len(MAGIC) + SALT_LENGTH]
        nonce = blob[len(MAGIC) + SALT_LENGTH : header_len]
        ciphertext = blob[header_len:]
        key = _derive_key(self._master_key, salt)
        try:
            payload = AESGCM(key).decrypt(nonce, ciphertext, AAD)
        except InvalidTag as exc:
            log.warning("secret store '%s' cannot be decrypted (wrong master key?)", self._path)
            raise InvalidSecretStoreError(
                f"cannot decrypt secrets file '{self.path}' (wrong master key or corruption)"
            ) from exc
        try:
            data = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise InvalidSecretStoreError(f"invalid secrets payload in '{self.path}'") from exc
        if not isinstance(data, dict) or any(
            not isinstance(k, str) or not isinstance(v, str) for k, v in data.items()
        ):
            raise InvalidSecretStoreError(
                f"secrets file '{self.path}' must map names to string values"
            )
        return data

    def _save(self) -> None:
        salt = os.urandom(SALT_LENGTH)
        nonce = os.urandom(NONCE_LENGTH)
        key = _derive_key(self._master_key, salt)
        payload = json.dumps(self._secrets).encode("utf-8")
        ciphertext = AESGCM(key).encrypt(nonce, payload, AAD)
        blob = MAGIC + salt + nonce + ciphertext
        directory = str(self._path.parent)
        fd, tmp_name = tempfile.mkstemp(dir=directory, prefix=self._path.name + ".")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(blob)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(tmp_name, 0o600)
            os.replace(tmp_name, self._path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise


def _write_managed_key(path: Path) -> bytes:
    """Create the 32-byte managed master key file (mode 600)."""
    raw = os.urandom(32)
    with open(path, "wb") as handle:
        handle.write(raw)
    os.chmod(path, 0o600)
    return raw


def _prepare_dir(directory: Path) -> None:
    """Create the store directory (mode 700) and enforce it on existing ones."""
    directory.mkdir(parents=True, exist_ok=True)
    os.chmod(directory, 0o700)
