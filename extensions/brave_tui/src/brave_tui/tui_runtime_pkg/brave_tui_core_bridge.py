"""Bridge for TUI runtime access to core bootstrap composition services."""

from __future__ import annotations

from brave.bootstrap import BootstrapCompositionRoot
from brave.core.bus.bus import Bus
from brave.core.extensions.registry import ExtensionRegistry


class RuntimeCoreBridge:
    """Wraps core bootstrap entry points used by TUI runtime orchestration."""

    def build_extension_registry(
        self,
        sources: list[str],
        known: ExtensionRegistry | None = None,
    ) -> ExtensionRegistry:
        return BootstrapCompositionRoot.build_extension_registry(sources, known)

    def create_bus(self) -> Bus:
        return BootstrapCompositionRoot.create_bus()

    def validate_registry_source(self, source: str) -> None:
        BootstrapCompositionRoot.build_extension_registry([source])
