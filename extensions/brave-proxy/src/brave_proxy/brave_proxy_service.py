"""Shared execution path for the brave-proxy capabilities, CLI, and TUI."""

from __future__ import annotations

from typing import Any

from brave_proxy.brave_proxy_env import BraveProxyEnv
from brave_proxy.brave_proxy_lists import BraveProxyLists
from brave_proxy.brave_proxy_payload import BraveProxyPayload
from brave_proxy.brave_proxy_preflight import BraveProxyPreflight
from brave_proxy.brave_proxy_settings import BraveProxySettings


class BraveProxyService:
    """Hold the settings, the lists, and the bound auth service. Serve every entry point."""

    def __init__(
        self,
        settings: BraveProxySettings,
        auth_service: Any | None,
        lists: BraveProxyLists,
    ) -> None:
        self._settings = settings
        self._lists = lists
        self._preflight = BraveProxyPreflight(auth_service)
        self._env = BraveProxyEnv(settings)

    @property
    def settings(self) -> BraveProxySettings:
        """Settings in effect for this service."""
        return self._settings

    @property
    def lists(self) -> BraveProxyLists:
        """Whitelist and blacklist of extension names."""
        return self._lists

    def preflight(self, payload: dict[str, object] | None = None) -> dict[str, object]:
        """Run the auth preflight for a provider on behalf of a listed extension."""
        parsed = self._require_extension(BraveProxyPayload.from_mapping(payload))
        result = self._preflight.run(parsed)
        result["extension"] = parsed.extension
        result["proxied"] = self._lists.is_whitelisted(parsed.extension)
        return result

    def provider_names(self) -> tuple[str, ...]:
        """Return the auth provider names known to the bound auth service."""
        return self._preflight.provider_names()

    def env(self, payload: dict[str, object] | None = None) -> dict[str, Any]:
        """Return the proxy environment for an extension. Blacklisted extensions get no proxy."""
        parsed = self._require_extension(BraveProxyPayload.from_mapping(payload))
        if not self._lists.is_whitelisted(parsed.extension):
            return {"env": {}, "purpose": parsed.purpose, "extension": parsed.extension, "proxied": False}
        result = self._env.build(parsed)
        result["extension"] = parsed.extension
        result["proxied"] = True
        return result

    @staticmethod
    def _require_extension(payload: BraveProxyPayload) -> BraveProxyPayload:
        if not payload.extension:
            raise ValueError("brave-proxy needs an extension name. fix: pass extension=<name> of the caller")
        return payload
