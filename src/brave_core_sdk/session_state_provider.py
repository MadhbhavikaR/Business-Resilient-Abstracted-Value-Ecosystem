"""Contract for an extension that saves its state into a BRAVE session."""

from __future__ import annotations

from typing import Any, Protocol


class SessionStateProvider(Protocol):
    """Saves and restores one named slice of session state.

    Attributes:
        key: Unique name for this slice, for example ``"terminal.shell"``.
            Use the owning extension name as a prefix.

    Captured state must be JSON-compatible. Do not store secrets in it;
    session payloads are encrypted, but CLI output shows the key names.

    """

    key: str

    def capture(self) -> dict[str, Any] | None:
        """Return the state to save, or None when there is nothing to save."""
        ...

    def working_directory(self) -> str | None:
        """Return the folder this slice is working in, or None."""
        ...

    def restore(self, state: dict[str, Any], fallback_cwd: str | None) -> bool:
        """Apply saved state. Return False when part of it could not be applied.

        Args:
            state: The saved slice. It is an empty dict when the session has none.
            fallback_cwd: The folder the session was created in.

        """
        ...
