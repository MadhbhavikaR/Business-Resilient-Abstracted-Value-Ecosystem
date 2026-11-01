"""BRAVE extension entry point for the Story 010 Textual shell."""

from __future__ import annotations

import sys

from brave_core_sdk import ExtensionContract

from services.tui_runtime_service import TuiRuntimeService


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
        return {
            "tui.sdk": runtime.extension_sdk(),
        }

    def run(self, context):  # noqa: ANN001 - extension contract hook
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
