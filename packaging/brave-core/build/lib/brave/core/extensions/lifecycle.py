"""State machine managing extension lifecycle transitions."""

from __future__ import annotations

import logging

from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError
from brave.core.extensions.contract import ExtensionContract


log = logging.getLogger(__name__)
STATE_LOADED = "loaded"
STATE_INITIALIZED = "initialized"
STATE_ACTIVE = "active"
STATE_STOPPED = "stopped"

_ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    STATE_LOADED: (STATE_INITIALIZED,),
    STATE_INITIALIZED: (STATE_ACTIVE, STATE_STOPPED),
    STATE_ACTIVE: (STATE_STOPPED,),
    STATE_STOPPED: (),
}


class ExtensionLifecycle:
    """Tracks per-extension lifecycle state and drives contract hooks.

    Extensions enter in the loaded state via register(). Transitions are
    initialize (loaded -> initialized, calls on_initialize(config)),
    activate (initialized -> active, calls on_activate()) and stop
    (initialized/active -> stopped, calls on_stop()). Unknown extensions
    raise ExtensionNotFoundError; invalid transitions raise ValueError. A
    hook that raises leaves the state unchanged so it can be retried.
    """

    def __init__(self) -> None:
        self._states: dict[str, str] = {}

    def register(self, extension: ExtensionContract) -> None:
        """Track an extension in the loaded state; duplicates are rejected."""
        if not isinstance(extension, ExtensionContract):
            raise TypeError("extension must be an instance of ExtensionContract")
        if extension.name in self._states:
            raise ValueError(f"extension '{extension.name}' is already registered")
        self._states[extension.name] = STATE_LOADED
        log.debug("registered extension '%s'", extension.name)

    def initialize(self, extension: ExtensionContract, config: object | None = None) -> None:
        """Move loaded -> initialized and call on_initialize(config)."""
        self._transition(extension, STATE_INITIALIZED)
        extension.on_initialize(config)
        self._states[extension.name] = STATE_INITIALIZED
        log.debug("extension '%s': loaded -> initialized", extension.name)

    def activate(self, extension: ExtensionContract) -> None:
        """Move initialized -> active and call on_activate()."""
        self._transition(extension, STATE_ACTIVE)
        extension.on_activate()
        self._states[extension.name] = STATE_ACTIVE
        log.debug("extension '%s': initialized -> active", extension.name)

    def stop(self, extension: ExtensionContract) -> None:
        """Move initialized/active -> stopped and call on_stop()."""
        previous = self.state_of(extension.name)
        self._transition(extension, STATE_STOPPED)
        extension.on_stop()
        self._states[extension.name] = STATE_STOPPED
        log.debug("extension '%s': %s -> stopped", extension.name, previous)

    def state_of(self, name: str) -> str:
        """Current state of a tracked extension by name."""
        if name not in self._states:
            raise ExtensionNotFoundError(f"extension '{name}' is not registered")
        return self._states[name]

    @property
    def states(self) -> dict[str, str]:
        """Copy of the current state per extension name."""
        return dict(self._states)

    def _transition(self, extension: ExtensionContract, target: str) -> None:
        name = extension.name
        if name not in self._states:
            raise ExtensionNotFoundError(f"extension '{name}' is not registered")
        current = self._states[name]
        if target not in _ALLOWED_TRANSITIONS[current]:
            raise ValueError(f"extension '{name}' cannot transition from '{current}' to '{target}'")
