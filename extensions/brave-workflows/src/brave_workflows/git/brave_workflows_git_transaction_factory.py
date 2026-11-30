"""Chooses the Git transaction for a run: a repository layer, or a disabled layer."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from brave_workflows.git.brave_workflows_disabled_git_transaction import DisabledGitTransaction
from brave_workflows.git.brave_workflows_git_cli import GitCli
from brave_workflows.git.brave_workflows_git_error import GitError
from brave_workflows.git.brave_workflows_git_repository_transaction import GitRepositoryTransaction
from brave_workflows.git.brave_workflows_git_transaction import GitTransaction

_LOG = logging.getLogger(__name__)
_GIT_NAME = "git"


class GitTransactionFactory:
    """Creates the Git transaction for one run.

    Args:
        runs_dir: Directory that stores run files. Its files are never reported as changes.
    """

    def __init__(self, runs_dir: Path) -> None:
        self._runs_dir = runs_dir

    def create(self, run_dir: Path, cwd: Path) -> GitTransaction:
        """Return a transaction for the repository that contains ``cwd``.

        Returns a disabled transaction and logs a warning when git is missing or
        ``cwd`` is not inside a repository.
        """
        executable = shutil.which(_GIT_NAME)
        if executable is None:
            return self._disabled("git executable not found. fix: install git and start the run again")
        try:
            root = GitCli.find_repository_root(executable, cwd)
        except OSError as error:
            raise GitError(
                f"git could not run: {error}. fix: check that {executable} is executable"
            ) from error
        if root is None:
            return self._disabled(
                f"{cwd} is not inside a git repository. fix: run the workflow from a git "
                "repository to record its changes"
            )
        return GitRepositoryTransaction(GitCli(executable, root), run_dir, self._runs_dir)

    @staticmethod
    def _disabled(reason: str) -> GitTransaction:
        message = f"git transaction layer disabled: {reason}"
        _LOG.warning(message)
        return DisabledGitTransaction(message)
