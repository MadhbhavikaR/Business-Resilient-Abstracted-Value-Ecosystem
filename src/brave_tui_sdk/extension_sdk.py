"""Stable extension SDK facade exposed by BRAVE TUI runtime."""

from __future__ import annotations

from brave_tui_sdk.sdk_namespace_factory import build_tui_sdk_namespaces


class TuiExtensionSdk:
    """Single entry point for all supported TUI extension APIs.

    Extensions receive one ``TuiExtensionSdk`` instance and then use the
    namespace properties (``commands``, ``events``, ``runtime`` and so on)
    instead of calling runtime internals directly.
    """

    def __init__(self, runtime: object, owner: str | None = None) -> None:
        """Bind runtime adapters to stable SDK namespaces.

        Args:
            runtime: Active TUI runtime instance provided by BRAVE.
            owner: Name of the extension that receives this facade. Workspace
                pages rendered through it show this name as their label.

        """
        for namespace, adapter in build_tui_sdk_namespaces(runtime, owner=owner).items():
            setattr(self, namespace, adapter)
        self._bind_optional_devtools(runtime)

    def __getattr__(self, name: str) -> object:
        """Point callers to ``sdk.runtime`` when a runtime method is used on the facade."""
        runtime_namespace = self.__dict__.get("runtime")
        if not name.startswith("_") and hasattr(runtime_namespace, name):
            raise AttributeError(
                f"'{type(self).__name__}' has no attribute '{name}'. Use 'sdk.runtime.{name}' instead."
            )
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")

    def _bind_optional_devtools(self, runtime: object) -> None:
        """Attach optional devtools namespace from the decoupled wheel."""
        try:
            from brave_tui_devtools_sdk import TuiSdkDevtools
        except ImportError:
            return
        self.devtools = TuiSdkDevtools(runtime)
