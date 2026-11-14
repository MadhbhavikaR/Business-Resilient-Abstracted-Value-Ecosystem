"""Owner-scoped, encrypted, versioned storage for shared files."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from pathlib import Path

from brave.core.exceptions.shared_file_not_found_error import SharedFileNotFoundError
from brave.core.shared_files.sealing_cipher import SealingCipher
from brave.core.shared_files.shared_file_name import SharedFileName

LARGE_FILE_BYTES = 100 * 1024 * 1024
_AAD_PREFIX = "brave-shared-file:v1"


class SharedFileStore:
    """Store encrypted file versions under ``<root>/<owner>/``.

    Each version is named ``<name>.<epoch>.bsf``. Writes never overwrite.
    The additional authenticated data binds each blob to its owner and name.
    """

    def __init__(
        self,
        root: Path,
        cipher: SealingCipher,
        *,
        clock: Callable[[], float] = time.time,
        large_file_bytes: int = LARGE_FILE_BYTES,
        on_large_file: Callable[[str, str, int], None] | None = None,
    ) -> None:
        self._root = root
        self._cipher = cipher
        self._clock = clock
        self._large_file_bytes = large_file_bytes
        self._on_large_file = on_large_file

    @property
    def root(self) -> Path:
        """Return the shared folder root."""
        return self._root

    def put(self, owner: str, name: str, data: bytes) -> Path:
        """Encrypt ``data`` as a new version of ``name`` for ``owner`` and return its path."""
        SharedFileName.validate_owner(owner)
        SharedFileName.validate_name(name)
        owner_dir = self._owner_dir(owner)
        sealed = self._cipher.seal(data, self._aad(owner, name))
        if len(data) > self._large_file_bytes and self._on_large_file is not None:
            self._on_large_file(owner, name, len(data))
        epoch = int(self._clock())
        while True:
            path = owner_dir / SharedFileName.versioned(name, epoch)
            try:
                self._write_new(path, sealed)
            except FileExistsError:
                epoch += 1
                continue
            return path

    def latest(self, owner: str, name: str) -> bytes:
        """Return the decrypted newest version of ``name`` for ``owner``."""
        SharedFileName.validate_owner(owner)
        SharedFileName.validate_name(name)
        owner_dir = self._owner_dir(owner)
        newest: tuple[int, Path] | None = None
        if owner_dir.is_dir():
            for entry in owner_dir.iterdir():
                parsed = SharedFileName.parse(entry.name)
                if parsed is None or parsed[0] != name:
                    continue
                if newest is None or parsed[1] > newest[0]:
                    newest = (parsed[1], entry)
        if newest is None:
            raise SharedFileNotFoundError(f"no shared file '{name}' for owner '{owner}'")
        blob = newest[1].read_bytes()
        return self._cipher.open_sealed(blob, self._aad(owner, name))

    def purge_expired(self, ttl_seconds: float) -> int:
        """Delete versions older than ``ttl_seconds`` and return the number removed."""
        if not self._root.is_dir():
            return 0
        cutoff = self._clock() - ttl_seconds
        removed = 0
        for owner_dir in self._root.iterdir():
            if not owner_dir.is_dir():
                continue
            for entry in owner_dir.iterdir():
                parsed = SharedFileName.parse(entry.name)
                if parsed is None or parsed[1] >= cutoff:
                    continue
                entry.unlink()
                removed += 1
        return removed

    def _owner_dir(self, owner: str) -> Path:
        self._prepare_dir(self._root)
        owner_dir = self._root / owner
        self._prepare_dir(owner_dir)
        return owner_dir

    @staticmethod
    def _prepare_dir(directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        os.chmod(directory, 0o700)

    @staticmethod
    def _write_new(path: Path, payload: bytes) -> None:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)

    @staticmethod
    def _aad(owner: str, name: str) -> bytes:
        return f"{_AAD_PREFIX}:{owner}:{name}".encode()
