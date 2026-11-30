"""Entry point for the minimal-extension extension."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from brave_core_sdk import CliCommand, CliResult, ExtensionContract


class MinimalExtension(ExtensionContract):
    """Minimal extension that reports its own name."""

    def __init__(self) -> None:
        """Register the extension under its manifest name."""
        super().__init__(name="minimal-extension", version="1.0.0")

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        return (
            CliCommand(
                name="minimal-extension:info",
                summary="Print the extension name and version",
                handler=self._info,
            ),
        )

    def _info(self, _args: dict[str, str]) -> CliResult:
        text = f"{self.name} {self.version}"
        return CliResult(text=text, data={"name": self.name, "version": self.version})
