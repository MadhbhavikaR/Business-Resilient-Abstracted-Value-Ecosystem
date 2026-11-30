"""TUI command that picks the Copilot session mode."""

from __future__ import annotations

import logging
import threading
from collections.abc import Mapping
from typing import Any

from brave_agents_sdk.harness_error import HarnessError
from brave_agents_sdk.harness_question_bridge import render_form
from brave_harness_copilot.brave_harness_copilot_acp_adapter import CopilotAcpAdapter

logger = logging.getLogger(__name__)

COMMAND = "/copilot:mode"
_PANEL = "copilot: mode"
_AUTOPILOT_SUFFIX = "#autopilot"
_AUTOPILOT_NOTE = "Autopilot runs tools without permission popups."
_MAN_PAGE = (
    f"# {COMMAND}\n\n"
    "Opens a popup that lists the Copilot session modes. Each entry shows the name and the description "
    "that Copilot reports. Choose one.\n\n"
    "Autopilot allows all tools and runs without permission popups. It is experimental.\n\n"
    "The choice applies to the next prompts in this TUI session only. "
    "The next TUI session starts in the mode that Copilot chooses.\n"
)


class CopilotModeCommand:
    """Registers ``/copilot:mode`` and applies the chosen mode to the adapter.

    Attributes:
        command: The slash command name.
    """

    command = COMMAND

    def __init__(self, adapter: CopilotAcpAdapter) -> None:
        """Bind the command to one adapter.

        Args:
            adapter: The adapter whose session mode the popup changes.
        """
        self._adapter = adapter
        self._services: Mapping[str, Any] = {}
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
        runtime = getattr(sdk, "runtime", None)
        commands = getattr(sdk, "commands", None)
        if runtime is None or commands is None:
            logger.debug("copilot: no TUI runtime in services (tui.sdk); %s is not registered", self.command)
            return False
        self._services = services
        commands.register(
            self.command,
            description="Pick the Copilot session mode: Agent, Plan, or Autopilot",
            handler=lambda app, args: self._open(app, runtime),
            man_page=_MAN_PAGE,
        )
        self._registered = True
        return True

    def _open(self, app: Any, runtime: Any) -> str:
        if not callable(getattr(app, "call_from_thread", None)):
            return (
                "copilot: the TUI cannot run background work. "
                f"fix: start the BRAVE TUI, then run {self.command}."
            )
        worker = threading.Thread(target=self._pick, args=(app, runtime), daemon=True)
        worker.start()
        return "copilot: choose a mode in the popup."

    def _pick(self, app: Any, runtime: Any) -> None:
        try:
            cards = self._adapter.list_modes()
            if not cards:
                app.call_from_thread(runtime.append_bottom_panel, _PANEL, "copilot offers no mode list.")
                return
            names = {card["id"]: card["name"] for card in cards}
            labels = {_label(card): card["id"] for card in cards}
            label_by_id = {mode_id: label for label, mode_id in labels.items()}
            current = self._adapter.current_mode()
            values = render_form(
                self._services,
                "copilot",
                "copilot: mode",
                "Choose the Copilot mode for the next prompts in this TUI session.",
                [
                    {
                        "name": "mode",
                        "kind": "dropdown",
                        "label": "Mode",
                        "options": list(labels),
                        "value": label_by_id.get(current, next(iter(labels))),
                    }
                ],
            )
            if values is None:
                app.call_from_thread(runtime.append_bottom_panel, _PANEL, "Mode unchanged.")
                return
            chosen = labels[str(values["mode"])]
            self._adapter.set_mode(chosen)
            message = f"Mode set to {names[chosen]}."
            if chosen.endswith(_AUTOPILOT_SUFFIX):
                message += f" {_AUTOPILOT_NOTE}"
        except (HarnessError, RuntimeError) as exc:
            app.call_from_thread(runtime.append_bottom_panel, _PANEL, str(exc))
            return
        app.call_from_thread(runtime.append_bottom_panel, _PANEL, message)


def _label(card: dict[str, str]) -> str:
    if not card["description"]:
        return card["name"]
    return f"{card['name']}: {card['description']}"
