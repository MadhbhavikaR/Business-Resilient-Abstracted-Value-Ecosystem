"""Saved workflow input values, kept in the encrypted secret store."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

_SECRET_PREFIX = "workflow-inputs."
_LOCKED_FIX = (
    "saved workflow inputs need the secret store. "
    "fix: set BRAVE_MASTER_KEY_MODE=env and BRAVE_MASTER_KEY=<master key>, "
    "or pass --master-key-mode prompt in a terminal"
)
_MANAGED_FIX = (
    "saving workflow inputs needs a master password. "
    "fix: set BRAVE_MASTER_KEY_MODE=env and BRAVE_MASTER_KEY=<master key>, "
    "or pass --master-key-mode prompt in a terminal"
)


def _secret_name(workflow_id: str) -> str:
    return f"{_SECRET_PREFIX}{workflow_id}"


class SavedWorkflowInputs:
    """Store one encrypted secret per workflow. Values never reach plain files."""

    def __init__(self, store: Any) -> None:
        self._store = store

    def load(self, workflow_id: str) -> dict[str, Any]:
        """Return the saved values for ``workflow_id``, or an empty mapping."""
        self._require_unlocked()
        name = _secret_name(workflow_id)
        if name not in self._store:
            return {}
        return dict(json.loads(self._store.get(name)))

    def names(self, workflow_id: str) -> list[str]:
        """Return the saved input names without their values."""
        return sorted(self.load(workflow_id))

    def save(self, workflow_id: str, values: Mapping[str, Any]) -> None:
        """Merge ``values`` into the saved set for ``workflow_id``.

        Raises:
            ValueError: When the store uses a managed key instead of a master password.
        """
        self._require_unlocked()
        if not self._store.requires_master_key:
            raise ValueError(_MANAGED_FIX)
        merged = self.load(workflow_id)
        merged.update(values)
        self._store.set(_secret_name(workflow_id), json.dumps(merged, sort_keys=True))

    def clear(self, workflow_id: str) -> bool:
        """Delete the saved values. Return ``False`` when nothing was saved."""
        self._require_unlocked()
        name = _secret_name(workflow_id)
        if name not in self._store:
            return False
        self._store.delete(name)
        return True

    def _require_unlocked(self) -> None:
        if not self._store.unlocked:
            raise ValueError(_LOCKED_FIX)
