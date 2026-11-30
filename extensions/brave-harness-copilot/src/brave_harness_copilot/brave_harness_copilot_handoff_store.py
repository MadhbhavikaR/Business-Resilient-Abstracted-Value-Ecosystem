"""Deletes Copilot handoff files that are older than the retention period."""

from __future__ import annotations

import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)

_SECONDS_PER_DAY = 86400.0
_HANDOFF_GLOB = "copilot-*.md"


class CopilotHandoffStore:
    """Prunes handoff files in one folder."""

    def __init__(self, directory: Path, retention_days: int) -> None:
        """Bind the store to a folder.

        Args:
            directory: Folder that holds the handoff files.
            retention_days: Files older than this many days are deleted.
        """
        self._directory = directory
        self._retention_seconds = retention_days * _SECONDS_PER_DAY

    def prune(self) -> list[Path]:
        """Delete handoff files whose modification time is older than the retention period.

        A file that cannot be deleted is logged and kept. The next prune tries it again.

        Returns:
            The paths that were deleted.
        """
        if not self._directory.is_dir():
            return []
        cutoff = time.time() - self._retention_seconds
        deleted: list[Path] = []
        for path in self._directory.glob(_HANDOFF_GLOB):
            try:
                if path.stat().st_mtime >= cutoff:
                    continue
                path.unlink()
            except OSError as exc:
                logger.warning("could not delete old handoff %s: %s", path, exc)
                continue
            deleted.append(path)
        return deleted
