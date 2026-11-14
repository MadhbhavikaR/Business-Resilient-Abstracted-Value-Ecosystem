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

from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.exceptions.secret_not_found_error import SecretNotFoundError
from brave.core.secrets.home_path import BRAVE_HOME_ENV, brave_home

log = logging.getLogger(__name__)

MAGIC = b"BRAVESEC1"
SALT_LENGTH = 16
NONCE_LENGTH = 12
KEY_FILE_SUFFIX = ".key"
PBKDF2_ITERATIONS = 480_000
AAD = b"brave-secret-store:v1"


class SecretStore:
    """Encrypted on-disk store of string secrets (tokens, credentials)."""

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
        self._prepare_dir(self._path.parent)
        key_file = self._path.parent / (self._path.stem + KEY_FILE_SUFFIX)
        if master_key is None:
            if not allow_managed_key:
                raise ValueError("master key is required when managed keys are disabled")
            if not key_file.is_file():
                self._write_managed_key(key_file)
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

    @staticmethod
    def _derive_key(master: bytes, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", master, salt, PBKDF2_ITERATIONS)

    def seal(self, plaintext: bytes, aad: bytes) -> bytes:
        """Encrypt ``plaintext`` with the master key. Output: salt, nonce, ciphertext."""
        salt = os.urandom(SALT_LENGTH)
        nonce = os.urandom(NONCE_LENGTH)
        key = self._derive_key(self._master_key, salt)
        return salt + nonce + AESGCM(key).encrypt(nonce, plaintext, aad)

    def open_sealed(self, blob: bytes, aad: bytes) -> bytes:
        """Decrypt a blob produced by :meth:`seal` with the same ``aad``."""
        header_len = SALT_LENGTH + NONCE_LENGTH
        if len(blob) < header_len + 16:
            raise InvalidSecretStoreError("sealed blob is truncated")
        salt = blob[:SALT_LENGTH]
        nonce = blob[SALT_LENGTH:header_len]
        key = self._derive_key(self._master_key, salt)
        try:
            return AESGCM(key).decrypt(nonce, blob[header_len:], aad)
        except InvalidTag as exc:
            raise InvalidSecretStoreError(
                "cannot decrypt sealed blob (wrong master key, wrong context, or corruption)"
            ) from exc

    @staticmethod
    def _write_managed_key(path: Path) -> bytes:
        raw = os.urandom(32)
        with open(path, "wb") as handle:
            handle.write(raw)
        os.chmod(path, 0o600)
        return raw

    @staticmethod
    def _prepare_dir(directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        os.chmod(directory, 0o700)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._secrets)

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self._secrets

    def __len__(self) -> int:
        return len(self._secrets)

    def get(self, name: str) -> str:
        try:
            return self._secrets[name]
        except KeyError:
            raise SecretNotFoundError(f"secret '{name}' is not stored") from None

    def set(self, name: str, value: str) -> None:
        if not isinstance(name, str) or not name:
            raise ValueError("secret names must be non-empty strings")
        if not isinstance(value, str):
            raise TypeError(f"secret values must be strings (got {type(value).__name__})")
        self._secrets[name] = value
        self._save()
        log.debug("stored secret '%s' in '%s'", name, self._path)

    def delete(self, name: str) -> None:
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
        key = self._derive_key(self._master_key, salt)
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
            raise InvalidSecretStoreError(f"secrets file '{self.path}' must map names to string values")
        return data

    def _save(self) -> None:
        salt = os.urandom(SALT_LENGTH)
        nonce = os.urandom(NONCE_LENGTH)
        key = self._derive_key(self._master_key, salt)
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
