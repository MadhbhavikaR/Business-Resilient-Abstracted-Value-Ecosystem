"""Result of the Git transaction layer for one run."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GitChangeReport:
    """Repository changes that one run made.

    Attributes:
        start_head: Commit id at run start. Empty when the repository has no commits.
        end_head: Commit id at run end. Empty when the repository has no commits.
        changed_files: Sorted paths, relative to the repository root, that the run changed.
    """

    start_head: str
    end_head: str
    changed_files: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-safe mapping of the report."""
        return {
            "startHead": self.start_head,
            "endHead": self.end_head,
            "changedFiles": list(self.changed_files),
        }
