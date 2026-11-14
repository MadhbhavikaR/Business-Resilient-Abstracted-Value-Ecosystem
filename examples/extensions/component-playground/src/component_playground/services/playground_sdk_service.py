"""Shared service access helpers for component-playground extension."""


class PlaygroundSdkService:
    """Compatibility accessor for BRAVE runtime service containers."""

    def __init__(self, services: object | None) -> None:
        self._services = services

    def get(self, name: str) -> object | None:
        if self._services is None:
            return None
        if hasattr(self._services, "get"):
            getter = self._services.get
            try:
                return getter(name)
            except (KeyError, TypeError):
                return None
        if isinstance(self._services, dict):
            return self._services.get(name)
        return None
