"""Shared headless CLI base for auth popup input."""

from __future__ import annotations

from collections.abc import Mapping
from typing import ClassVar

from brave_core_sdk import CliCommand, CliParameter, CliResult

_SECRET_MASK = "********"


class AuthPopupCli:
    """Validate popup input from the command line.

    Subclasses set ``CONTROLLER``, ``SUMMARY``, ``PARAMETERS``, and ``SECRET_KEYS``.
    The ``MODEL.validate`` method of the controller is the same rule set the popup uses.
    """

    CONTROLLER: ClassVar[type]
    SUMMARY: ClassVar[str] = ""
    PARAMETERS: ClassVar[tuple[CliParameter, ...]] = ()
    SECRET_KEYS: ClassVar[frozenset[str]] = frozenset()

    @property
    def kind(self) -> str:
        """Return the popup kind used in the command name."""
        return self.CONTROLLER.KIND

    def command(self) -> CliCommand:
        """Return the ``auth:popup:<kind>`` command."""
        return CliCommand(
            name=f"auth:popup:{self.kind}",
            summary=self.SUMMARY,
            parameters=self.PARAMETERS,
            handler=self.run,
        )

    def run(self, args: Mapping[str, str]) -> CliResult:
        """Validate the input and report the accepted keys with secrets masked."""
        values = {param.name: str(args.get(param.name, "")) for param in self.PARAMETERS}
        payload = self.CONTROLLER.MODEL.validate(values)
        shown = {key: (_SECRET_MASK if key in self.SECRET_KEYS else value) for key, value in payload.items()}
        if not shown:
            text = f"auth popup '{self.kind}' needs no input"
        else:
            pairs = ", ".join(f"{key}={value}" for key, value in shown.items())
            text = f"auth popup '{self.kind}' input accepted: {pairs}"
        return CliResult(text=text, data={"kind": self.kind, "accepted": shown})
