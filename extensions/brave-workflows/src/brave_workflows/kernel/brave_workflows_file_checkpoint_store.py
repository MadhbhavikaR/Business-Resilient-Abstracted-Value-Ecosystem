"""Checkpoint store that writes one JSON file per run."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from brave_workflows.kernel.brave_workflows_checkpoint_store import CheckpointStore

_RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_CHECKPOINT_NAME = "checkpoint.json"


class FileCheckpointStore(CheckpointStore):
    """Stores each checkpoint at ``<root>/<run_id>/checkpoint.json``.

    Writes go to a temporary file first. ``os.replace`` then makes the
    update atomic, so a reader never sees a partial file.

    Args:
        root: Directory that holds one folder per run.
    """

    def __init__(self, root: Path) -> None:
        self._root = root

    def save(self, run_id: str, checkpoint: dict[str, Any]) -> None:
        """Atomically replace the checkpoint file of a run."""
        run_dir = self._run_dir(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        target = run_dir / _CHECKPOINT_NAME
        temporary = run_dir / f"{_CHECKPOINT_NAME}.tmp"
        temporary.write_text(json.dumps(checkpoint, sort_keys=True, indent=2), encoding="utf-8")
        os.replace(temporary, target)

    def load(self, run_id: str) -> dict[str, Any] | None:
        """Return the stored checkpoint, or None if the file is missing."""
        target = self._run_dir(run_id) / _CHECKPOINT_NAME
        if not target.exists():
            return None
        loaded = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError(f"checkpoint for run {run_id} is not a JSON object")
        return loaded

    def _run_dir(self, run_id: str) -> Path:
        if not _RUN_ID_PATTERN.fullmatch(run_id):
            raise ValueError(f"invalid run id: {run_id!r}")
        return self._root / run_id
