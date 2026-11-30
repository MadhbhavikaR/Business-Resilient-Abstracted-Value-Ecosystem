"""Auth preflight for an outbound provider call."""

from __future__ import annotations

from typing import Any

from brave_proxy.brave_proxy_payload import BraveProxyPayload

DEFAULT_PROBE_TARGET = "/"


class BraveProxyPreflight:
    """Check that a named auth provider can reach its target."""

    def __init__(self, auth_service: Any | None) -> None:
        self._auth = auth_service

    def run(self, payload: BraveProxyPayload) -> dict[str, object]:
        """Probe the provider and return a result dict with ``ok``, ``status``, and ``fix``."""
        if self._auth is None:
            raise RuntimeError(
                "brave-proxy cannot run preflight because the auth service is not bound. "
                "fix: install and enable the auth extension"
            )
        if not payload.provider:
            raise ValueError(
                "brave-proxy preflight needs a provider name. "
                f"fix: pass provider=<name>, one of {list(self.provider_names())}"
            )
        names = self.provider_names()
        if payload.provider not in names:
            raise ValueError(
                f"brave-proxy provider '{payload.provider}' is not configured. fix: use one of {list(names)}"
            )
        target = payload.probe_target or DEFAULT_PROBE_TARGET
        response = self._auth.request(payload.provider, "GET", target)
        ok = bool(response.ok)
        status = int(response.status)
        return {
            "ok": ok,
            "status": status,
            "provider": payload.provider,
            "purpose": payload.purpose,
            "probe_target": target,
            "summary": f"{payload.provider} responded with HTTP {status}",
            "fix": "" if ok else f"check credentials for '{payload.provider}' with auth:status",
        }

    def provider_names(self) -> tuple[str, ...]:
        """Return the auth provider names, or an empty tuple when auth is absent."""
        if self._auth is None:
            return ()
        return tuple(self._auth.provider_names())
