"""Settings for the brave-proxy extension and their defaults."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class BraveProxySettings:
    """Proxy settings. The defaults here match ``config.yaml``."""

    DEFAULT_PROXY_URL = ""
    DEFAULT_NO_PROXY = "localhost,127.0.0.1"
    DEFAULT_PURPOSE = "external"
    PURPOSES = ("external", "mcp")

    proxy_url: str = DEFAULT_PROXY_URL
    no_proxy: str = DEFAULT_NO_PROXY

    @classmethod
    def from_config(cls, config: Mapping[str, object]) -> BraveProxySettings:
        """Build settings from the flat ``extensions.brave-proxy.*`` section."""
        values: dict[str, str] = {}
        for key in ("proxy_url", "no_proxy"):
            if key not in config:
                continue
            raw = config[key]
            if not isinstance(raw, str):
                raise ValueError(
                    f"brave-proxy setting '{key}' must be text, got {type(raw).__name__}. "
                    f"fix: set extensions.brave-proxy.{key} to a string"
                )
            values[key] = raw.strip()
        return cls(**values)
