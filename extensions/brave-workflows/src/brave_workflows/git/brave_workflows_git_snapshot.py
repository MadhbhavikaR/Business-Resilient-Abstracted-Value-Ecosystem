"""Start state of a run: the HEAD commit and the digests of paths that differ from HEAD."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from brave_workflows.git.brave_workflows_git_error import GitError


@dataclass(frozen=True)
class GitSnapshot:
    """Repository state at run start.

    Attributes:
        start_head: Commit id at run start. Empty when the repository has no commits.
        files: Digest of each path that differed from HEAD at run start.
    """

    start_head: str
    files: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-safe mapping of the snapshot."""
        return {"startHead": self.start_head, "files": dict(self.files)}

    @staticmethod
    def from_dict(data: object) -> GitSnapshot:
        """Build a snapshot from a mapping written by ``to_dict``.

        Raises:
            GitError: If the mapping does not have the snapshot shape.
        """
        if not isinstance(data, dict):
            raise GitError("git snapshot is not a mapping. fix: delete the run and start again")
        start_head = data.get("startHead")
        files = data.get("files")
        if not isinstance(start_head, str) or not isinstance(files, dict):
            raise GitError("git snapshot has the wrong shape. fix: delete the run and start again")
        return GitSnapshot(start_head=start_head, files={str(k): str(v) for k, v in files.items()})
