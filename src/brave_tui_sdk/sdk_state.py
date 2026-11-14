"""SDK namespace for extension-scoped runtime key/value state."""

from __future__ import annotations


class TuiSdkState:
    """Simple key/value state helpers for one extension."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

    def set(self, extension_id: str, key: str, value: object) -> None:
        """Persist one state value for an extension."""
        self._runtime.set_extension_state(extension_id, key, value)

    def get(self, extension_id: str, key: str, default: object | None = None) -> object | None:
        """Read one state value, or return ``default`` when missing."""
        return self._runtime.get_extension_state(extension_id, key, default)

    def clear(self, extension_id: str, key: str | None = None) -> None:
        """Delete one key, or clear all keys for an extension."""
        self._runtime.clear_extension_state(extension_id, key)
