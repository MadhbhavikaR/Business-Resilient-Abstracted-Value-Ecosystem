"""Validated payload for the brave-proxy preflight and env capabilities."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from brave_proxy.brave_proxy_settings import BraveProxySettings

ALLOWED_KEYS = frozenset({"extension", "provider", "probe_target", "purpose", "proxy_url", "no_proxy"})


@dataclass(frozen=True)
class BraveProxyPayload:
    """Caller input for a proxy capability. Empty or None means absent."""

    extension: str = ""
    provider: str = ""
    probe_target: str = ""
    purpose: str = BraveProxySettings.DEFAULT_PURPOSE
    proxy_url: str = ""
    no_proxy: str = ""

    @classmethod
    def from_mapping(cls, payload: Mapping[str, object] | None) -> BraveProxyPayload:
        """Validate a raw payload and return a typed value."""
        if payload is None:
            return cls()
        unknown = sorted(set(payload) - ALLOWED_KEYS)
        if unknown:
            raise ValueError(
                f"brave-proxy payload has unknown keys {unknown}. fix: use only {sorted(ALLOWED_KEYS)}"
            )
        values: dict[str, str] = {}
        for key, raw in payload.items():
            if raw is None:
                continue
            if not isinstance(raw, str):
                raise ValueError(
                    f"brave-proxy payload key '{key}' must be text, got {type(raw).__name__}. "
                    f"fix: pass '{key}' as a string"
                )
            values[key] = raw.strip()
        purpose = values.get("purpose") or BraveProxySettings.DEFAULT_PURPOSE
        if purpose not in BraveProxySettings.PURPOSES:
            raise ValueError(
                f"brave-proxy purpose '{purpose}' is not valid. "
                f"fix: use one of {', '.join(BraveProxySettings.PURPOSES)}"
            )
        values["purpose"] = purpose
        return cls(**values)
