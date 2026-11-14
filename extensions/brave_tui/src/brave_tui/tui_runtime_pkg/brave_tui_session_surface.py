"""App surface that the session controller reads and writes."""

from __future__ import annotations

from typing import Protocol


class SessionSurface(Protocol):
    """The workspace operations a session needs."""

    def snapshot_bottom_panel(self) -> list[dict[str, object]]:
        """Return the transcript blocks as plain dicts."""
        ...

    def load_bottom_panel(self, blocks: list[dict[str, object]]) -> None:
        """Replace the transcript with saved blocks."""
        ...

    def notify(self, text: str) -> None:
        """Show a short status line to the user."""
        ...

    def set_workflow_locked(self, locked: bool) -> None:
        """Lock or unlock the command center while a workflow is running or saved."""
        ...

    def command_running(self) -> bool:
        """Return True while a ``!!`` shell command owns the command center."""
        ...

    def restore_screen(self, name: str | None) -> None:
        """Open the named activity page, or close the open page when name is None."""
        ...
