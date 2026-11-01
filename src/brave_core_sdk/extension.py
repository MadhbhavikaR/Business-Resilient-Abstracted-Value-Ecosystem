"""Base contract that BRAVE extensions implement."""

from __future__ import annotations

from collections.abc import Iterable

from brave_core_sdk.cli_extension_contract import CliExtensionContract
from brave_core_sdk.default_cli_contract_policy import DefaultCliContractPolicy
from brave_core_sdk.extension_metadata import ExtensionMetadata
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
        metadata: ExtensionMetadata = ExtensionMetadata.from_inputs(
            name=name,
            version=version,
            capabilities=capabilities,
            input_types=input_types,
            output_types=output_types,
            prerequisites=prerequisites,
        )
        self.name: str = metadata.name
        self.version: str = metadata.version
        self.capabilities: frozenset[str] = metadata.capabilities
        self.input_types: tuple[str, ...] = metadata.input_types
        self.output_types: tuple[str, ...] = metadata.output_types
        self.prerequisites: tuple[str, ...] = metadata.prerequisites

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
        return DefaultCliContractPolicy().build_for_extension(self)
