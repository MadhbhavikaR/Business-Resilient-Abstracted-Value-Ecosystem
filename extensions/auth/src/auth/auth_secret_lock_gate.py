"""Opens a secrets-locked blocking event for the auth extension."""

from __future__ import annotations

from brave_core_sdk.blocking_event import BlockingEvent
from brave_core_sdk.blocking_gate import SECRETS_LOCKED_KIND, BlockingGate

SECRETS_LOCKED_REASON = "Secrets are locked. Enter the master key to continue."


class AuthSecretLockGate:
    """Blocks editing while the secret store is locked.

    Args:
        gate: Shared blocking gate, or None when the platform has none.
        store: Secret store that exposes an ``unlocked`` flag, or None.
    """

    def __init__(self, gate: BlockingGate | None, store: object | None) -> None:
        self._gate = gate
        self._store = store

    def block_if_locked(self) -> BlockingEvent | None:
        """Open the event when the store is locked. Return the open event."""
        if self._gate is None or self._store is None:
            return None
        if bool(getattr(self._store, "unlocked", False)):
            return None
        return self._gate.block(SECRETS_LOCKED_KIND, SECRETS_LOCKED_REASON)

    def on_unlocked(self) -> int:
        """Close every secrets-locked event. Return how many closed."""
        if self._gate is None:
            return 0
        return self._gate.resolve_kind(SECRETS_LOCKED_KIND)
