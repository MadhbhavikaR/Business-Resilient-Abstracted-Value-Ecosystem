"""Content digest of one working-tree file, used to detect changes during a run."""

from __future__ import annotations

import hashlib
from pathlib import Path

MISSING_DIGEST = "<missing>"
_CHUNK_BYTES = 65536


class FileFingerprint:
    """Computes SHA-256 digests of files. Returns a fixed marker for missing files."""

    @staticmethod
    def of(path: Path) -> str:
        """Return the hex digest of the file, or ``MISSING_DIGEST`` when it is not a file."""
        if not path.is_file():
            return MISSING_DIGEST
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(_CHUNK_BYTES), b""):
                digest.update(chunk)
        return digest.hexdigest()
