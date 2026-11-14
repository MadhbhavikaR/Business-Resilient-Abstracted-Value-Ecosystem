"""Cancel signal that never fires. Used when the caller passes none."""

from __future__ import annotations


class NeverCancelSignal:
    """Cancel signal that always reports False."""

    @property
    def is_cancelled(self) -> bool:
        """Return False. The invocation is never cancelled."""
        return False
