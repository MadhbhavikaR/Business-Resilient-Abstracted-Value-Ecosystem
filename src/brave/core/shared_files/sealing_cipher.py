"""Protocol for objects that seal and open bytes with the master key."""

from __future__ import annotations

from typing import Protocol


class SealingCipher(Protocol):
    """Encrypts and decrypts blobs bound to additional authenticated data."""

    def seal(self, plaintext: bytes, aad: bytes) -> bytes: ...

    def open_sealed(self, blob: bytes, aad: bytes) -> bytes: ...
