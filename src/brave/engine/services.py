"""Registry of named service objects shared between extensions."""

from __future__ import annotations


class ServiceRegistry:
    """Named services that extensions expose to one another.

    The engine registers a service for every entry in the mapping an
    extension's ``provide_services`` hook returns, after activation; other
    extensions look instances up by name (for example ``"http.client"``).
    A duplicate registration raises ValueError so ownership of a service
    name stays unambiguous.
    """

    def __init__(self) -> None:
        self._services: dict[str, object] = {}

    @staticmethod
    def _validate_name(name: str) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("service names must be non-empty strings")

    def add(self, name: str, service: object) -> None:
        """Register ``service`` under a previously unused ``name``."""
        self._validate_name(name)
        if name in self._services:
            raise ValueError(f"duplicate service name '{name}'")
        self._services[name] = service

    def get(self, name: str) -> object:
        """Return the registered instance; KeyError when unknown."""
        try:
            return self._services[name]
        except KeyError:
            raise KeyError(f"unknown service '{name}'") from None

    def items(self) -> tuple[tuple[str, object], ...]:
        """Immutable snapshot of registered name-service pairs in insertion order."""
        return tuple(self._services.items())

    @property
    def names(self) -> tuple[str, ...]:
        """Registered service names in registration order."""
        return tuple(self._services)

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self._services

    def __len__(self) -> int:
        return len(self._services)
