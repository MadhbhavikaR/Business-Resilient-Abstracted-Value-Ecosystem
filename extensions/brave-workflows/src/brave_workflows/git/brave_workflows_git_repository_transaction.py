"""Git transaction backed by a real repository. Stores the start snapshot in the run directory."""

from __future__ import annotations

import json
from pathlib import Path

from brave_workflows.git.brave_workflows_file_fingerprint import FileFingerprint
from brave_workflows.git.brave_workflows_git_change_report import GitChangeReport
from brave_workflows.git.brave_workflows_git_cli import GitCli
from brave_workflows.git.brave_workflows_git_error import GitError
from brave_workflows.git.brave_workflows_git_snapshot import GitSnapshot
from brave_workflows.git.brave_workflows_git_transaction import GitTransaction

_SNAPSHOT_FILE = "git-transaction.json"
_CLEAN_DIGEST = "<clean>"


class GitRepositoryTransaction(GitTransaction):
    """Tracks changes in a repository between ``begin`` and ``finish``.

    A path counts as changed when its digest differs from the start state. A
    path that was clean at start counts as changed when it is dirty at end.

    Args:
        git: Git commands for the repository.
        run_dir: Directory that stores the start snapshot of this run.
        ignored_dir: Directory whose files are never reported. Use the runs directory,
            so that the layer does not report its own run files.
    """

    def __init__(self, git: GitCli, run_dir: Path, ignored_dir: Path) -> None:
        self._git = git
        self._snapshot_path = run_dir / _SNAPSHOT_FILE
        self._ignored_dir = ignored_dir.resolve()

    @property
    def enabled(self) -> bool:
        return True

    @property
    def warning(self) -> str:
        return ""

    def begin(self) -> None:
        """Store the start snapshot. A resumed run keeps the snapshot of its first start."""
        if self._snapshot_path.exists():
            return
        snapshot = GitSnapshot(start_head=self._git.head(), files=self._digests())
        self._snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        self._snapshot_path.write_text(json.dumps(snapshot.to_dict(), sort_keys=True), encoding="utf-8")

    def finish(self) -> GitChangeReport:
        """Return the paths whose state differs from the start snapshot."""
        start = self._load()
        current = self._digests()
        changed = sorted(
            path
            for path in set(start.files) | set(current)
            if start.files.get(path, _CLEAN_DIGEST) != current.get(path, _CLEAN_DIGEST)
        )
        return GitChangeReport(
            start_head=start.start_head,
            end_head=self._git.head(),
            changed_files=tuple(changed),
        )

    def _load(self) -> GitSnapshot:
        if not self._snapshot_path.is_file():
            raise GitError(f"no git snapshot at {self._snapshot_path}. fix: start the run before it finishes")
        try:
            data = json.loads(self._snapshot_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise GitError(
                f"git snapshot {self._snapshot_path} is not JSON. fix: delete the run and start again"
            ) from error
        return GitSnapshot.from_dict(data)

    def _digests(self) -> dict[str, str]:
        digests: dict[str, str] = {}
        for relative in self._git.status_paths():
            absolute = (self._git.repo_root / relative).resolve()
            if self._is_ignored(absolute):
                continue
            digests[relative] = FileFingerprint.of(absolute)
        return digests

    def _is_ignored(self, absolute: Path) -> bool:
        return absolute == self._ignored_dir or self._ignored_dir in absolute.parents
