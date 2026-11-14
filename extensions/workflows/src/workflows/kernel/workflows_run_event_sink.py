"""Port for receiving run events."""

from __future__ import annotations

from abc import ABC, abstractmethod

from workflows.kernel.workflows_run_event import RunEvent


class RunEventSink(ABC):
    """Destination for run events, such as memory, a file, or a bus."""

    @abstractmethod
    def accept(self, event: RunEvent) -> None:
        """Store or forward one event.

        Args:
            event: The event to deliver.
        """
