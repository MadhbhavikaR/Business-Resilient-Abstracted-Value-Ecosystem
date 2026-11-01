"""Stable extension SDK facade exposed by BRAVE TUI runtime."""

from __future__ import annotations

from brave_tui_sdk.sdk_namespace_factory import build_tui_sdk_namespaces


class TuiExtensionSdk:
    """Single entry point for all supported TUI extension APIs.

    Extensions receive one ``TuiExtensionSdk`` instance and then use the
    namespace properties (``commands``, ``events``, ``runtime`` and so on)
    instead of calling runtime internals directly.
    """

    def __init__(self, runtime) -> None:
        """Bind runtime adapters to stable SDK namespaces.

        Args:
            runtime: Active TUI runtime instance provided by BRAVE.
        """
        for namespace, adapter in build_tui_sdk_namespaces(runtime).items():
            setattr(self, namespace, adapter)
