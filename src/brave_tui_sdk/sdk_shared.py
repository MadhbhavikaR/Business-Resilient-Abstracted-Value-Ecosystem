"""Owner-scoped encrypted shared file namespace for extensions."""

from __future__ import annotations

from pathlib import Path


class TuiSdkShared:
    """Read and write encrypted shared files under the bound extension's owner folder."""

    def __init__(self, runtime: object, owner: str | None = None) -> None:
        """Bind the shared namespace to the host runtime and the extension owner."""
        self._runtime = runtime
        self._owner = owner

    def put(self, name: str, data: bytes) -> Path:
        """Store ``data`` as a new encrypted version of ``name`` and return its path."""
        return self._store().put(self._require_owner(), name, bytes(data))

    def get(self, name: str) -> bytes:
        """Return the decrypted newest version of ``name`` for this extension."""
        return self._store().latest(self._require_owner(), name)

    def _store(self) -> object:
        return self._runtime.shared_file_store()

    def _require_owner(self) -> str:
        if not self._owner:
            raise RuntimeError("shared files require an extension owner")
        return self._owner
