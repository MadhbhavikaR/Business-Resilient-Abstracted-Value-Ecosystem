"""Workflow artifact store and cleanup debt retries."""

from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4


class ArtifactStore:
    """Stores workflow artifacts outside sqlite persistence records."""

    def __init__(self, home_root: Path) -> None:
        self._home_root = Path(home_root).expanduser()
        self._workflow_root = self._home_root / "runtime" / "workflows"
        self._promoted_root = self._home_root / "cache" / "artifacts"
        self._cleanup_debt: list[dict[str, object]] = []
        self._workflow_root.mkdir(parents=True, exist_ok=True)
        self._promoted_root.mkdir(parents=True, exist_ok=True)

    def create(self, workflow_id: str, name: str, content: bytes) -> str:
        artifact_id = str(uuid4())
        directory = self._workflow_root / workflow_id
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{artifact_id}__{name}"
        path.write_bytes(content)
        return artifact_id

    def list_ids(self, workflow_id: str) -> list[str]:
        directory = self._workflow_root / workflow_id
        if not directory.exists():
            return []
        ids = []
        for item in directory.iterdir():
            if "__" not in item.name:
                continue
            ids.append(item.name.split("__", 1)[0])
        return sorted(ids)

    def promote(self, workflow_id: str, artifact_id: str, target_name: str | None = None) -> Path:
        source = self._find_artifact_path(workflow_id, artifact_id)
        if source is None:
            raise FileNotFoundError(f"artifact not found: {artifact_id}")
        name = target_name or source.name
        destination = self._promoted_root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        return destination

    def cleanup(self, workflow_id: str) -> bool:
        directory = self._workflow_root / workflow_id
        if not directory.exists():
            return True
        try:
            shutil.rmtree(directory)
            return True
        except OSError as exc:
            self._cleanup_debt.append(
                {
                    "workflow_id": workflow_id,
                    "path": str(directory),
                    "attempts": 1,
                    "error": str(exc),
                }
            )
            return False

    def retry_cleanup_debt(self) -> int:
        remaining: list[dict[str, object]] = []
        resolved = 0
        for debt in self._cleanup_debt:
            path = Path(str(debt["path"]))
            if not path.exists():
                resolved += 1
                continue
            try:
                shutil.rmtree(path)
                resolved += 1
            except OSError as exc:
                debt["attempts"] = int(debt.get("attempts", 0)) + 1
                debt["error"] = str(exc)
                remaining.append(debt)
        self._cleanup_debt = remaining
        return resolved

    def cleanup_debt(self) -> list[dict[str, object]]:
        return [dict(item) for item in self._cleanup_debt]

    def _find_artifact_path(self, workflow_id: str, artifact_id: str) -> Path | None:
        directory = self._workflow_root / workflow_id
        if not directory.exists():
            return None
        for item in directory.iterdir():
            if item.name.startswith(f"{artifact_id}__"):
                return item
        return None
