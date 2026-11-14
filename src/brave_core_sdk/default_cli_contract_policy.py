"""Default CLI metadata policy used by extension contracts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from brave_core_sdk.cli_extension_contract import CliExtensionContract
from brave_core_sdk.cli_invocation import CliInvocation

if TYPE_CHECKING:
    from brave_core_sdk.extension import ExtensionContract


class DefaultCliContractPolicy:
    """Build default CLI metadata without launcher-script coupling."""

    _INTERACTIVE_EXTENSIONS = frozenset({"tui", "brave_tui"})

    def build_for_extension(self, extension: ExtensionContract) -> CliExtensionContract:
        """Return the default CLI contract for an extension.

        Args:
            extension: Extension whose name and interactivity drive the contract.

        Returns:
            A CLI contract with one ``brave extension run <extension-directory>`` invocation.

        """
        extension_name = str(extension.name)
        return CliExtensionContract(
            extension_name=extension_name,
            strategy=self._strategy_for(extension_name),
            invocations=(
                CliInvocation(
                    command="brave extension run <extension-directory>",
                    summary="Run extension entrypoint via BRAVE command runtime.",
                ),
            ),
        )

    def _strategy_for(self, extension_name: str) -> str:
        if extension_name in self._INTERACTIVE_EXTENSIONS:
            return "interactive"
        return "cli-first"
