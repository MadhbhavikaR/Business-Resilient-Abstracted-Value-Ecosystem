"""Port for saving run checkpoints."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CheckpointStore(ABC):
    """Saves and loads the state of a run after each step."""

    @abstractmethod
    def save(self, run_id: str, checkpoint: dict[str, Any]) -> None:
        """Replace the stored checkpoint of a run.

        Args:
            run_id: Identifier of the run.
            checkpoint: JSON serializable state of the run.
        """

    @abstractmethod
    def load(self, run_id: str) -> dict[str, Any] | None:
        """Return the stored checkpoint, or None if none exists.

        Raises:
            ValueError: If the run id is invalid or the stored file is not a JSON object.
        """
