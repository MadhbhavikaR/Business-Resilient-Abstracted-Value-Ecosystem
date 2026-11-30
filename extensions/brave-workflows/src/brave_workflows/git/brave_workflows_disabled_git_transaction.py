"""Null transaction used when git is missing or the working directory is not a repository."""

from __future__ import annotations

from brave_workflows.git.brave_workflows_git_change_report import GitChangeReport
from brave_workflows.git.brave_workflows_git_transaction import GitTransaction


class DisabledGitTransaction(GitTransaction):
    """Does nothing. Carries the reason the layer is off.

    Args:
        reason: Why the layer is disabled. Names the fix.
    """

    def __init__(self, reason: str) -> None:
        if not reason:
            raise ValueError("a disabled git transaction needs a reason")
        self._reason = reason

    @property
    def enabled(self) -> bool:
        return False

    @property
    def warning(self) -> str:
        return self._reason

    def begin(self) -> None:
        """Do nothing."""

    def finish(self) -> GitChangeReport:
        """Return an empty report."""
        return GitChangeReport(start_head="", end_head="", changed_files=())
