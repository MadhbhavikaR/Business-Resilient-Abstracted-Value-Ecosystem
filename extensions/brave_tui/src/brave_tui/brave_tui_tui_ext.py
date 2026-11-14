"""BRAVE extension entry point for the Story 010 Textual shell."""

from __future__ import annotations

import sys

from brave.engine import OwnerScopedService
from brave_core_sdk import ExtensionContract
from brave_core_sdk.output import Output
from brave_tui_sdk.extension_sdk import TuiExtensionSdk

from brave_tui.services.brave_tui_tui_runtime_service import TuiRuntimeService
from brave_tui.tui_interaction.brave_tui_tui_interaction_renderer import TuiInteractionRenderer

INTERACTION_RENDERER_SERVICE = "interaction.renderer.tui"


class TuiExtension(ExtensionContract):
    """Interactive extension that hosts the keyboard-first TUI shell."""

    def __init__(self) -> None:
        super().__init__(name="brave_tui", version="0.1.0", capabilities=("tui",))
        self._config: dict[str, object] = {}
        self._runtime_service = TuiRuntimeService(self._config)

    def on_initialize(self, config=None) -> None:
        self._config = dict(config or {})
        self._runtime_service = TuiRuntimeService(self._config)

    def provide_services(self, context) -> dict[str, object]:
        """Expose the TUI SDK service surface."""
        runtime = self._runtime_service.runtime()
        self._runtime_service.apply_general_config(context)
        services = getattr(context, "services", None) if context is not None else None
        self._runtime_service.bind_services(services)
        sdk = runtime.extension_sdk()
        return {
            "tui.sdk": OwnerScopedService(lambda owner: TuiExtensionSdk(runtime, owner=owner)),
            INTERACTION_RENDERER_SERVICE: TuiInteractionRenderer(sdk.runtime),
        }

    def run(self, context: object) -> list[Output]:
        """Run interactively in a TTY, otherwise skip to avoid test hangs."""
        interactive = bool(self._config.get("interactive", True))
        if not interactive:
            return []
        if not sys.stdout.isatty() and not bool(self._config.get("interactive_non_tty", False)):
            return []
        self._runtime_service.apply_general_config(context)
        services = getattr(context, "services", None) if context is not None else None
        self._runtime_service.bind_services(services)
        self._runtime_service.runtime().run()
        return []
