"""SDK namespace for workflow artifact storage and promotion."""

from __future__ import annotations

from pathlib import Path


class TuiSdkArtifacts:
    """Artifact helper methods exposed to extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

    def create(self, workflow_id: str, name: str, content: bytes) -> str:
        """Create one workflow artifact and return its artifact id."""
        return self._runtime.artifacts.create(workflow_id, name, content)

    def list_ids(self, workflow_id: str) -> list[str]:
        """List artifact ids currently recorded for one workflow."""
        return self._runtime.artifacts.list_ids(workflow_id)

    def promote(self, workflow_id: str, artifact_id: str, target_name: str | None = None) -> Path:
        """Promote an artifact to durable output storage.

        Args:
            workflow_id: Workflow that owns the artifact.
            artifact_id: Artifact id returned by :meth:`create`.
            target_name: Optional explicit output file name.

        Returns:
            Path: Absolute path of the promoted artifact.

        """
        return self._runtime.artifacts.promote(workflow_id, artifact_id, target_name=target_name)
