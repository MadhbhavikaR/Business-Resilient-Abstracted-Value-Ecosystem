"""Port that tracks the repository changes of one workflow run."""

from __future__ import annotations

from abc import ABC, abstractmethod

from brave_workflows.git.brave_workflows_git_change_report import GitChangeReport


class GitTransaction(ABC):
    """Snapshots the repository at run start and reports what the run changed.

    The runner calls ``begin`` once at run start and ``finish`` at run end.
    A disabled transaction reports ``enabled`` as False and carries a warning.
    """

    @property
    @abstractmethod
    def enabled(self) -> bool:
        """True when the layer tracks changes for this run."""

    @property
    @abstractmethod
    def warning(self) -> str:
        """Reason the layer is disabled. Empty when it is enabled."""

    @abstractmethod
    def begin(self) -> None:
        """Record the repository state at run start.

        Raises:
            GitError: If git cannot read the repository state.
        """

    @abstractmethod
    def finish(self) -> GitChangeReport:
        """Compare the repository with the start state and return the changes.

        Raises:
            GitError: If git cannot read the repository state.
        """
