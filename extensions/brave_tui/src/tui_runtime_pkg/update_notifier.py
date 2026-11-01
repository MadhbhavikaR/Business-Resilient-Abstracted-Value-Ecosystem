"""Release-based update checks for CLI and foundational extensions."""

from __future__ import annotations

from tui_runtime_pkg.release_update_notifier import (
    ReleaseUpdateNotifier as ReleaseUpdateNotifier,
)
from tui_runtime_pkg.update_action import UpdateAction as UpdateAction

__all__ = ("ReleaseUpdateNotifier", "UpdateAction")
