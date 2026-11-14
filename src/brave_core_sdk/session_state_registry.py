"""Registry that collects session state from every provider in the process."""

from __future__ import annotations

from typing import Any

from brave_core_sdk.session_state_provider import SessionStateProvider


class SessionStateRegistry:
    """Holds session state providers keyed by their ``key``.

    Registering a key again replaces the earlier provider. This keeps
    reloads from creating duplicates.
    """

    def __init__(self) -> None:
        """Create an empty registry."""
        self._providers: dict[str, SessionStateProvider] = {}

    def register(self, provider: SessionStateProvider) -> None:
        """Register a provider under its key."""
        if not provider.key.strip():
            raise ValueError("session state provider key is empty. fix: set a non-empty key")
        self._providers[provider.key] = provider

    def keys(self) -> list[str]:
        """Return the registered provider keys."""
        return list(self._providers)

    def capture(self) -> dict[str, dict[str, Any]]:
        """Collect the state of every provider that has something to save."""
        state: dict[str, dict[str, Any]] = {}
        for key, provider in self._providers.items():
            captured = provider.capture()
            if captured is not None:
                state[key] = dict(captured)
        return state

    def working_directory(self) -> str | None:
        """Return the first folder reported by a provider, in registration order."""
        for provider in self._providers.values():
            cwd = provider.working_directory()
            if cwd:
                return cwd
        return None

    def restore(self, state: dict[str, Any], fallback_cwd: str | None) -> list[str]:
        """Restore every registered provider. Return the keys that failed to restore."""
        failed: list[str] = []
        for key, provider in self._providers.items():
            saved = state.get(key)
            slice_state = dict(saved) if isinstance(saved, dict) else {}
            if not provider.restore(slice_state, fallback_cwd):
                failed.append(key)
        return failed


_DEFAULT_REGISTRY = SessionStateRegistry()


def default_session_state_registry() -> SessionStateRegistry:
    """Return the process-wide registry that extensions register into."""
    return _DEFAULT_REGISTRY
