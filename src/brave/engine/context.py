"""Typed handle passed to extensions when they run."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from brave.core.bus.bus import Bus
from brave.core.config.models import Config
from brave.core.extensions.registry import ExtensionRegistry
from brave.engine.services import ServiceRegistry


@dataclass(frozen=True)
class EngineContext:
    """Execution context for one extension's ``run`` call.

    ``name`` is the extension's own name; ``config`` is the fully resolved
    platform config (use ``section("extensions.<name>")`` for your own keys);
    ``bus`` is the shared core output bus; ``services`` holds service objects
    exposed by already-started extensions (may be absent in standalone contexts).
    ``logger`` defaults to a logger scoped per extension name under
    ``brave.extensions.<name>``. ``registry`` holds every manifest that the
    engine starts, so an extension can read the declarations of its peers.
    ``root`` is the directory that holds the extension's ``extension.yaml`` and
    its ``resources/`` folder. It is None when the manifest has no source path.
    """

    name: str
    config: Config
    bus: Bus
    services: ServiceRegistry | None = None
    logger: logging.Logger | None = None
    registry: ExtensionRegistry | None = None
    root: Path | None = None

    def __post_init__(self) -> None:
        if self.logger is None:
            object.__setattr__(self, "logger", logging.getLogger(f"brave.extensions.{self.name}"))
