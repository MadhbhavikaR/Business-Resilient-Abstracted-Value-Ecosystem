"""TUI command that clears the Copilot tool approvals saved with "always"."""

from __future__ import annotations

import logging
from collections.abc import Mapping

from brave_agents_sdk.harness_approval_store import HarnessApprovalStore
from brave_agents_sdk.harness_error import HarnessError

logger = logging.getLogger(__name__)

COMMAND = "/copilot:reset-allowed-tools"
HARNESS_NAME = "copilot"
_MAN_PAGE = (
    f"# {COMMAND}\n\n"
    'Clears the tool approvals that you saved with "always" in a Copilot permission popup. '
    "After the reset, Copilot asks again for each tool.\n\n"
    "The command clears only the Copilot approvals. Approvals of other harnesses stay.\n"
)


class CopilotResetAllowedToolsCommand:
    """Registers ``/copilot:reset-allowed-tools`` and clears the saved Copilot approvals.

    Attributes:
        command: The slash command name.
    """

    command = COMMAND

    def __init__(self) -> None:
        """Create the command with the shared approval store."""
        self._store = HarnessApprovalStore()
        self._registered = False

    def register(self, services: Mapping[str, object]) -> bool:
        """Register the command when the host has a TUI.

        Args:
            services: The services that the host passes to the extension.

        Returns:
            True when the command is registered. False when the host has no TUI.
        """
        if self._registered:
            return True
        sdk = services.get("tui.sdk") if "tui.sdk" in services else None
        commands = getattr(sdk, "commands", None)
        if commands is None:
            logger.debug("copilot: no TUI commands in services (tui.sdk); %s is not registered", self.command)
            return False
        commands.register(
            self.command,
            description='Clear the tool approvals saved with "always" for Copilot',
            handler=lambda _app, _args: self._reset(),
            man_page=_MAN_PAGE,
        )
        self._registered = True
        return True

    def _reset(self) -> str:
        try:
            removed = self._store.clear(HARNESS_NAME)
        except HarnessError as exc:
            return f"copilot: allowed tools were not reset: {exc}"
        if removed == 0:
            return "copilot: no saved tool approvals to clear."
        return f"copilot: cleared {removed} saved tool approval(s). Copilot asks again for these tools."
