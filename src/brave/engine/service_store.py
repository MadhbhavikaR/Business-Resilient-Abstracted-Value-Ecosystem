"""Shared storage behind the engine service registry."""

from __future__ import annotations

from collections.abc import Callable


class ServiceStore:
    """Holds plain services, owner-scoped factories, and per-owner instances.

    The root registry and every owner-bound view share one store, so a
    service added later is visible to every view.
    """

    def __init__(self) -> None:
        self.services: dict[str, object] = {}
        self.owner_factories: dict[str, Callable[[str], object]] = {}
        self.owner_instances: dict[tuple[str, str], object] = {}
