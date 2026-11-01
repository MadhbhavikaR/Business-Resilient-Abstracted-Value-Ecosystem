"""Base contract that BRAVE extensions implement."""

from __future__ import annotations

from collections.abc import Iterable

from brave_core_sdk.cli_extension_contract import CliExtensionContract
from brave_core_sdk.cli_invocation import CliInvocation
from brave_core_sdk.output import Output


class ExtensionContract:
    """Base class for BRAVE extensions."""

    def __init__(
        self,
        name: str,
        version: str = "0.1.0",
        capabilities: Iterable[str] = (),  # noqa: B006
        input_types: Iterable[str] = (),  # noqa: B006
        output_types: Iterable[str] = (),  # noqa: B006
        prerequisites: Iterable[str] = (),  # noqa: B006
    ) -> None:
        """Initialize extension metadata and declared contracts."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("name must be a non-empty string")
        if not isinstance(version, str) or not version.strip():
            raise ValueError("version must be a non-empty string")
        self.name = name
        self.version = version
        self.capabilities = frozenset(capabilities)
        self.input_types = tuple(input_types)
        self.output_types = tuple(output_types)
        self.prerequisites = tuple(prerequisites)

    def on_initialize(self, config: object | None = None) -> None:
        """Run one-time setup before activation."""

    def on_activate(self) -> None:
        """Activate runtime resources after initialization."""

    def on_stop(self) -> None:
        """Release resources during shutdown."""

    def run(self, context: object) -> list[Output]:
        """Execute one extension cycle."""
        return []

    def provide_services(self, context: object) -> dict[str, object]:
        """Expose shared services to other extensions."""
        return {}

    def cli_contract(self) -> CliExtensionContract:
        """Return CLI metadata used by BRAVE tooling."""
        return _DefaultCliContractPolicy().build_for_extension(self)


class _DefaultCliContractPolicy:
    """Build default CLI metadata without launcher-script coupling."""

    _INTERACTIVE_EXTENSIONS = frozenset({"tui", "brave_tui"})

    def build_for_extension(self, extension: ExtensionContract) -> CliExtensionContract:
        extension_name = str(extension.name)
        return CliExtensionContract(
            extension_name=extension_name,
            strategy=self._strategy_for(extension_name),
            invocations=(
                CliInvocation(
                    command=f"brave extension run {extension_name}",
                    summary="Run extension entrypoint via BRAVE command runtime.",
                ),
            ),
        )

    def _strategy_for(self, extension_name: str) -> str:
        if extension_name in self._INTERACTIVE_EXTENSIONS:
            return "interactive"
        return "cli-first"
