"""TUI slash commands that let the user allow or disallow programs for ``!!``."""

from __future__ import annotations

from typing import TYPE_CHECKING

from brave_terminal.brave_terminal_allowed_programs_store import TerminalAllowedProgramsStore
from brave_terminal.brave_terminal_settings import TerminalSettings

if TYPE_CHECKING:
    from brave_tui_sdk.extension_sdk import TuiExtensionSdk

_ALLOW = "/terminal:allow"
_DISALLOW = "/terminal:disallow"


class TerminalAllowCommands:
    """Registers ``/terminal:allow`` and ``/terminal:disallow``. Typing them is the user's permission."""

    def __init__(self, store: TerminalAllowedProgramsStore, settings: TerminalSettings) -> None:
        self._store = store
        self._settings = settings

    def register(self, sdk: TuiExtensionSdk) -> None:
        sdk.commands.register(
            _ALLOW,
            description="Allow a program to run with !! in a live terminal",
            handler=lambda app, args: self._allow(args),
        )
        sdk.commands.register(
            _DISALLOW,
            description="Remove a program that /terminal:allow added",
            handler=lambda app, args: self._disallow(args),
        )

    def _allow(self, args: list[str]) -> str:
        try:
            name = _single_program(args, _ALLOW)
            self._store.add(name)
        except ValueError as error:
            return str(error)
        return f"allowed {name.lower()} for !!. Run !!{name.lower()} to start it."

    def _disallow(self, args: list[str]) -> str:
        try:
            name = _single_program(args, _DISALLOW).lower()
        except ValueError as error:
            return str(error)
        if not self._store.remove(name):
            return f"{name} was not allowed by {_ALLOW}."
        if name in {item.lower() for item in self._settings.interactive_commands}:
            return f"removed {name} from the allowed list. It stays in interactive_commands in config.yaml."
        return f"removed {name} from the allowed list."


def _single_program(args: list[str], command: str) -> str:
    if len(args) != 1:
        raise ValueError(f"usage: {command} <program>. fix: pass one program name, for example copilot")
    return args[0]
