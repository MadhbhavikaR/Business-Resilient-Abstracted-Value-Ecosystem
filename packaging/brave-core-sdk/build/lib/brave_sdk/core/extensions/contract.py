"""Base contract that BRAVE extensions implement."""

from __future__ import annotations

from collections.abc import Iterable

from brave_sdk.core.bus.output import Output
from brave_sdk.core.extensions.cli_contract import CliExtensionContract
from brave_sdk.core.extensions.cli_invocation import CliInvocation


class ExtensionContract:
    """Base class for BRAVE extensions.

    Subclass this class when you create a new extension.
    BRAVE calls lifecycle hooks (`on_initialize`, `on_activate`, `run`, `on_stop`)
    and reads metadata to resolve dependencies and capabilities.
    """

    def __init__(
        self,
        name: str,
        version: str = "0.1.0",
        capabilities: Iterable[str] = (),  # noqa: B006
        input_types: Iterable[str] = (),  # noqa: B006
        output_types: Iterable[str] = (),  # noqa: B006
        prerequisites: Iterable[str] = (),  # noqa: B006
    ) -> None:
        """Initialize extension metadata and declared contracts.

        Args:
            name: Unique extension name from ``extension.yaml``.
            version: Semantic version string (for example ``"1.2.0"``).
            capabilities: Feature names this extension can provide to others.
            input_types: Input payload types this extension accepts.
            output_types: Output payload types this extension emits.
            prerequisites: Resources needed before the extension can run.

        Raises:
            ValueError: If ``name`` or ``version`` is empty.

        """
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
        """Run one-time setup before activation.

        Override this method to read config, allocate clients, or validate startup
        assumptions. BRAVE calls it once before ``on_activate``.
        """

    def on_activate(self) -> None:
        """Activate runtime resources after initialization.

        Override this method for work that should happen when the extension becomes
        live (for example event subscriptions or background setup).
        """

    def on_stop(self) -> None:
        """Release resources during shutdown.

        Override this method to close files, sockets, and other long-lived objects.
        """

    def run(self, context: object) -> list[Output]:
        """Execute one extension cycle.

        Args:
            context: Runtime context object provided by BRAVE.

        Returns:
            list[Output]: Output envelopes for BRAVE to publish.
        """
        return []

    def provide_services(self, context: object) -> dict[str, object]:
        """Expose shared services to other extensions.

        Args:
            context: Runtime context object provided by BRAVE.

        Returns:
            dict[str, object]: Service-name to service-instance mapping.
        """
        return {}

    def cli_contract(self) -> CliExtensionContract:
        """Return CLI metadata used by BRAVE tooling.

        Returns:
            CliExtensionContract: The default invocation strategy/commands for
            this extension.
        """
        command = f"./bin/brave-cli.sh extension/{self.name}"
        return CliExtensionContract(
            extension_name=self.name,
            strategy="interactive" if self.name in {"tui", "brave_tui"} else "cli-first",
            invocations=(
                CliInvocation(
                    command=command,
                    summary="Run extension entrypoint via BRAVE CLI.",
                ),
            ),
        )
