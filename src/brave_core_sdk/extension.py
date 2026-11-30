"""Base contract that BRAVE extensions implement."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from brave_core_sdk.cli_command import CliCommand
from brave_core_sdk.cli_extension_contract import CliExtensionContract
from brave_core_sdk.default_cli_contract_policy import DefaultCliContractPolicy
from brave_core_sdk.extension_metadata import ExtensionMetadata
from brave_core_sdk.output import Output


class ExtensionContract:
    """Base class for BRAVE extensions.

    Subclass this and pass a unique ``name`` and the capabilities you provide.
    The engine calls the lifecycle hooks in this order: ``on_initialize``,
    ``on_activate``, ``provide_services``, then ``run`` once the TUI loop has
    exited. ``on_stop`` runs at shutdown, in reverse start order.

    See ``docs/architecture/extension-guide.md`` for the full walkthrough.
    """

    def __init__(
        self,
        name: str,
        version: str = "0.1.0",
        capabilities: Iterable[str] = (),
        input_types: Iterable[str] = (),
        output_types: Iterable[str] = (),
        prerequisites: Iterable[str] = (),
    ) -> None:
        """Initialize extension metadata and declared contracts.

        Args:
            name: Unique extension name. Must match ``name`` in ``extension.yaml``.
            version: Semantic version string of this extension.
            capabilities: Capability names this extension provides.
            input_types: Bus type names this extension accepts.
            output_types: Bus type names this extension publishes.
            prerequisites: Names of extensions that must start first.

        Raises:
            ValueError: If ``name`` or ``version`` is empty.

        """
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
        """Run one-time setup before activation.

        Read your settings here. The engine passes the
        ``extensions.<name>`` section of the resolved config. Do not start
        threads, tasks, or network sessions in this hook.

        Args:
            config: Settings section for this extension, or ``None``.

        """

    def on_activate(self) -> None:
        """Activate runtime resources after initialization.

        Open clients, files, or sessions. Start background tasks from an input
        handler instead, because no event loop runs yet.
        """

    def on_stop(self) -> None:
        """Release resources during shutdown.

        Called in reverse start order. Should not raise: a failure stops the
        remaining shutdown hooks. Close what ``on_activate`` or ``run`` opened.
        """

    def run(self, context: object) -> list[Output]:
        """Execute one extension cycle.

        Called once per active extension after the TUI loop exits. Return
        the outputs. The engine collects them from the return value.

        Args:
            context: An ``EngineContext`` with ``name``, ``config``, ``bus``,
                ``services``, and ``logger``.

        Returns:
            Outputs produced by this cycle. Empty by default.

        """
        return []

    def provide_services(self, context: object) -> dict[str, object]:
        """Expose shared services to other extensions.

        Called once after activation, before the TUI loop starts. Keys are
        capability names that consumers list in ``required_capabilities``.

        Args:
            context: An ``EngineContext``. ``context.services`` already holds
                services from extensions that started earlier.

        Returns:
            Mapping of service name to service object. Empty by default.

        """
        return {}

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        """Return headless commands for ``brave exec``.

        Each command runs without the TUI. The same name works as a slash
        command in the TUI. Declare commands in the extension's ``*_cli.py``
        module and return them here. Empty by default.

        Args:
            config: The ``extensions.<name>`` settings section, the same
                mapping that ``on_initialize`` receives. Use it to build
                command choices from settings.

        Returns:
            The commands this extension exposes.

        """
        return ()

    def cli_contract(self) -> CliExtensionContract:
        """Return CLI metadata used by BRAVE tooling.

        The default is built by ``DefaultCliContractPolicy``. Override it only
        when the extension needs a custom command surface.

        Returns:
            The ``CliExtensionContract`` for this extension.

        """
        return DefaultCliContractPolicy().build_for_extension(self)
