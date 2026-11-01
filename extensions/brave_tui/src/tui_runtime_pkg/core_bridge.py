"""Bridge for TUI runtime access to core bootstrap composition services."""

from __future__ import annotations

from brave.bootstrap import BootstrapCompositionRoot


class RuntimeCoreBridge:
    """Wraps core bootstrap entry points used by TUI runtime orchestration."""

    def build_extension_registry(self, sources: list[str]):  # noqa: ANN201 - delegated protocol
        return BootstrapCompositionRoot.build_extension_registry(sources)

    def create_bus(self):  # noqa: ANN201 - delegated protocol
        return BootstrapCompositionRoot.create_bus()

    def validate_registry_source(self, source: str) -> None:
        BootstrapCompositionRoot.build_extension_registry([source])
