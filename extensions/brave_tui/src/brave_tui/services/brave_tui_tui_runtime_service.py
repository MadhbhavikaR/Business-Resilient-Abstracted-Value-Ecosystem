"""Shared runtime service helpers for BRAVE TUI extension."""

from __future__ import annotations

from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime


class TuiRuntimeService:
    """Owns runtime lifecycle orchestration for the extension."""

    def __init__(self, config: dict[str, object]) -> None:
        self._config = config
        self._runtime: TuiRuntime | None = None

    def runtime(self) -> TuiRuntime:
        if self._runtime is None:
            self._runtime = TuiRuntime(self._config)
        return self._runtime

    def bind_services(self, services: object | None) -> None:
        if services is not None:
            self.runtime().bind_services(services)

    def apply_general_config(self, context: object) -> None:
        root = getattr(context, "root", None) if context is not None else None
        self.runtime().set_extension_root(root)
        config = getattr(context, "config", None) if context is not None else None
        if config is None:
            return
        self.runtime().set_general_config(config.section("general"))
