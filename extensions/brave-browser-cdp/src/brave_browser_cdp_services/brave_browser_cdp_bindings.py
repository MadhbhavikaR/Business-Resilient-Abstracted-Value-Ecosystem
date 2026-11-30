"""Hold the runtime services that the platform binds to this extension."""

from __future__ import annotations


class BraveBrowserCdpBindings:
    """Store the optional ``auth`` and ``http.client`` services."""

    def __init__(self) -> None:
        """Start with no bound services."""
        self.auth_service: object | None = None
        self.brave_http_client: object | None = None

    def bind(self, services: object | None) -> None:
        """Read the optional services from the runtime service registry.

        Args:
            services: Runtime service registry from the extension context.
        """
        self.auth_service = None
        self.brave_http_client = None
        if services is None:
            return
        contains = getattr(services, "__contains__", None)
        get_value = getattr(services, "get", None)
        if not callable(contains) or not callable(get_value):
            return
        if contains("auth"):
            self.auth_service = get_value("auth")
        if contains("http.client"):
            self.brave_http_client = get_value("http.client")
