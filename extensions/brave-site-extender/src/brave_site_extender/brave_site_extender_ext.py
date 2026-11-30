"""Entry point for the brave-site-extender extension."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from brave_core_sdk import CliCommand, CliParameter, CliResult, ExtensionContract

from brave_site_extender.brave_site_extender_generator import ExtensionGenerator

GENERATE_COMMAND = "site:generate"


class SiteExtenderExtension(ExtensionContract):
    """Generate a BRAVE extension from a captured web UI flow."""

    def __init__(self) -> None:
        """Declare the extension. The command reads its settings from ``cli_commands``."""
        super().__init__(name="brave-site-extender", version="0.1.0", capabilities=())

    def provide_services(self, context: object) -> dict[str, object]:
        """Export no services. The generator needs none."""
        del context
        return {}

    def run(self, context: object) -> list[object]:
        """No runtime outputs are emitted by this extension."""
        del context
        return []

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        """Expose ``site:generate``."""
        settings = dict(config)
        return (
            CliCommand(
                name=GENERATE_COMMAND,
                summary="Generate an extension from a webui:analyze result",
                handler=lambda args: self._generate(args, settings),
                parameters=(
                    CliParameter(name="analysis", description="Path to analysis.yaml", required=True),
                    CliParameter(name="base_url", description="Base URL of the captured API", required=True),
                    CliParameter(name="name", description="Name of the generated extension", required=True),
                ),
            ),
        )

    def _generate(self, args: dict[str, str], settings: Mapping[str, Any]) -> CliResult:
        output_directory = str(settings.get("output_directory", "")).strip()
        if not output_directory:
            raise ValueError(
                "output_directory is not set. fix: set output_directory in extensions.brave-site-extender"
            )
        target = ExtensionGenerator().generate(
            Path(args["analysis"]).expanduser(),
            args["base_url"],
            args["name"],
            Path(output_directory).expanduser(),
        )
        return CliResult(text=f"generated extension at {target}")
