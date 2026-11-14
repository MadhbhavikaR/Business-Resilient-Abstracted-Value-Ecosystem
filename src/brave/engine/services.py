"""Registry of named service objects shared between extensions."""

from __future__ import annotations

from collections.abc import Callable

from brave.engine.service_store import ServiceStore


class ServiceRegistry:
    """Named services that extensions expose to one another.

    The engine registers a service for every entry in the mapping an
    extension's ``provide_services`` hook returns, after activation; other
    extensions look instances up by name (for example ``"http.client"``).
    A duplicate registration raises ValueError so ownership of a service
    name stays unambiguous.

    ``bound_to(owner)`` returns a live view for one extension. Owner-scoped
    services resolve through that view with the owner name. The root
    registry (no owner) cannot resolve owner-scoped services.
    """

    def __init__(self, owner: str | None = None, *, store: ServiceStore | None = None) -> None:
        self._owner = owner
        self._store = store if store is not None else ServiceStore()

    @staticmethod
    def _validate_name(name: str) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("service names must be non-empty strings")

    def _ensure_unused(self, name: str) -> None:
        if name in self._store.services or name in self._store.owner_factories:
            raise ValueError(f"duplicate service name '{name}'")

    def add(self, name: str, service: object) -> None:
        """Register ``service`` under a previously unused ``name``."""
        self._validate_name(name)
        self._ensure_unused(name)
        self._store.services[name] = service

    def add_owner_scoped(self, name: str, factory: Callable[[str], object]) -> None:
        """Register a factory that builds one instance per consumer name."""
        self._validate_name(name)
        self._ensure_unused(name)
        self._store.owner_factories[name] = factory

    def bound_to(self, owner: str) -> ServiceRegistry:
        """Return a live view of this registry that resolves for ``owner``."""
        self._validate_name(owner)
        return ServiceRegistry(owner=owner, store=self._store)

    def get(self, name: str) -> object:
        """Return the registered instance; KeyError when unknown."""
        if name in self._store.services:
            return self._store.services[name]
        if name in self._store.owner_factories:
            return self._resolve_owner_scoped(name)
        raise KeyError(f"unknown service '{name}'")

    def _resolve_owner_scoped(self, name: str) -> object:
        if self._owner is None:
            raise ValueError(
                f"service '{name}' is owner-scoped and needs an extension view. "
                "fix: read it from the context.services of the extension that uses it."
            )
        key = (self._owner, name)
        if key not in self._store.owner_instances:
            factory = self._store.owner_factories[name]
            self._store.owner_instances[key] = factory(self._owner)
        return self._store.owner_instances[key]

    def remove(self, name: str) -> None:
        """Remove a service registered during a failed engine start."""
        self._store.services.pop(name, None)
        self._store.owner_factories.pop(name, None)
        for key in [key for key in self._store.owner_instances if key[1] == name]:
            del self._store.owner_instances[key]

    def items(self) -> tuple[tuple[str, object], ...]:
        """Immutable snapshot of plain service pairs in insertion order."""
        return tuple(self._store.services.items())

    @property
    def names(self) -> tuple[str, ...]:
        """Plain service names in registration order."""
        return tuple(self._store.services)

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and (name in self._store.services or name in self._store.owner_factories)

    def __len__(self) -> int:
        return len(self._store.services) + len(self._store.owner_factories)
