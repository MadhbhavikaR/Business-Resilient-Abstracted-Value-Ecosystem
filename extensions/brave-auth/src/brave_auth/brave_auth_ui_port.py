"""Optional TUI access for the auth extension.

Auth resolves the TUI SDK on each use. The TUI service can register after
auth, and it is absent in headless runs.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from brave_tui_sdk.extension_sdk import TuiExtensionSdk

_log: logging.Logger = logging.getLogger(__name__)

_STATUS_SLOT = "right"
_STATUS_PRIORITY = 9


class AuthUiPort:
    """Show auth status and recovery notices when a TUI is running."""

    def __init__(self, resolve_sdk: Callable[[], TuiExtensionSdk | None]) -> None:
        self._resolve_sdk = resolve_sdk

    @property
    def sdk(self) -> TuiExtensionSdk | None:
        """Return the auth-owned TUI SDK, or ``None`` in headless runs."""
        return self._resolve_sdk()

    def show_status(self, text: str) -> None:
        """Show ``text`` in the auth status slot. Headless runs write a log line."""
        sdk = self.sdk
        if sdk is None:
            _log.info("auth status: %s", text)
            return
        sdk.status.set(
            extension_id="brave-auth",
            slot=_STATUS_SLOT,
            text=str(text),
            priority=_STATUS_PRIORITY,
        )

    def notify_recovery(self, provider: str, message: str) -> None:
        """Push a warning with a ``/login`` action. Headless runs write a log line."""
        sdk = self.sdk
        if sdk is None:
            _log.warning("auth recovery for '%s': %s", provider, message)
            return
        sdk.notifications.push(
            severity="warning",
            source="brave-auth",
            text=message,
            action_command=f"/login {provider}",
        )
