"""Owner-scoped service marker used by ``provide_services`` hooks."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class OwnerScopedService:
    """Marks a ``provide_services`` value that needs the consumer's name.

    ``factory`` receives the name of the extension that asks for the service
    and returns the instance for that extension. The engine builds one
    instance per consumer and reuses it for every later lookup by that
    consumer.
    """

    factory: Callable[[str], object]
