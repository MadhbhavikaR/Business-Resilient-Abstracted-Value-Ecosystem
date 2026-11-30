"""Proxy environment policy for child processes and MCP server launches."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from brave_proxy.brave_proxy_payload import BraveProxyPayload
from brave_proxy.brave_proxy_settings import BraveProxySettings

ALLOWED_SCHEMES = ("http", "https", "socks5", "socks5h")


class BraveProxyEnv:
    """Build the proxy environment variables for a caller."""

    def __init__(self, settings: BraveProxySettings) -> None:
        self._settings = settings

    def build(self, payload: BraveProxyPayload) -> dict[str, Any]:
        """Return ``{env, purpose}``. The CLI value wins over the settings value."""
        proxy_url = payload.proxy_url or self._settings.proxy_url
        no_proxy = payload.no_proxy or self._settings.no_proxy
        if not proxy_url:
            raise ValueError(
                "brave-proxy has no proxy URL. "
                "fix: pass proxy_url=<url> or set extensions.brave-proxy.proxy_url"
            )
        scheme = urlsplit(proxy_url).scheme
        if scheme not in ALLOWED_SCHEMES:
            raise ValueError(
                f"brave-proxy proxy URL scheme '{scheme}' is not allowed. "
                f"fix: use one of {', '.join(ALLOWED_SCHEMES)}"
            )
        env = {
            "HTTP_PROXY": proxy_url,
            "HTTPS_PROXY": proxy_url,
            "ALL_PROXY": proxy_url,
            "NO_PROXY": no_proxy,
        }
        return {"env": env, "purpose": payload.purpose}
