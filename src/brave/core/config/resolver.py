"""Resolution of ordered config layers into a single Config."""

from __future__ import annotations

import logging
from typing import Any

from brave.core.config.models import Config
from brave.core.exceptions.config_error import ConfigError

log = logging.getLogger(__name__)


class ConfigLayerResolver:
    """Merge named flat dotted-key layers left-to-right into one Config."""

    def __call__(self, layers: list[tuple[str, dict[str, Any]]]) -> Config:
        values: dict[str, Any] = {}
        sources: dict[str, str] = {}
        for name, layer in layers:
            if not isinstance(name, str) or not name:
                raise ConfigError(f"layer names must be non-empty strings: {name!r}")
            for key, value in layer.items():
                if not isinstance(key, str) or not key:
                    raise ConfigError(f"layer '{name}' has an invalid key: {key!r}")
                values[key] = value
                sources[key] = name
        counts = ", ".join(f"{name}:{len(layer)}" for name, layer in layers) or "no layers"
        log.debug("resolved %d keys from [%s]", len(values), counts)
        return Config(values=values, sources=sources)


resolve_config = ConfigLayerResolver()
