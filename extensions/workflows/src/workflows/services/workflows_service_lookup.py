"""Lookup contract for named peer services."""

from __future__ import annotations

from typing import Protocol


class ServiceLookup(Protocol):
    """Named service lookup. ``ServiceRegistry`` and ``dict`` both satisfy it."""

    def __contains__(self, name: object) -> bool: ...

    def get(self, name: str) -> object: ...
