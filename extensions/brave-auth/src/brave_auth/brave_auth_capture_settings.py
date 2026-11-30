"""Validated settings for the bearer-token capture auth kind."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

_DEFAULT_EDGE_PATH = "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"
_DEFAULT_PROFILE_DIR = "~/.brave/auth-capture/edge-profile"
_DEFAULT_TIMEOUT_SECONDS = 300
_MIN_TIMEOUT_SECONDS = 1
_MAX_TIMEOUT_SECONDS = 600
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})


@dataclass(frozen=True)
class AuthCaptureSettings:
    """Where to capture the bearer token and how long to wait for it.

    ``origin`` is the scheme and host only. ``path_prefix`` limits the requests
    that can carry the token. Plain HTTP is allowed only for loopback hosts.
    """

    provider: str
    origin: str
    start_url: str
    path_prefix: str
    timeout_seconds: int
    edge_path: Path
    profile_dir: Path

    @classmethod
    def from_config(cls, provider: str, config: dict[str, object]) -> AuthCaptureSettings:
        """Validate the provider config for the capture kind.

        Raises:
            ValueError: A required setting is missing or outside its allowed range.
        """
        origin = _text(config, "origin", provider).rstrip("/")
        parts = urlsplit(origin)
        if parts.scheme not in ("https", "http") or not parts.hostname:
            raise ValueError(
                f"auth provider '{provider}' has an invalid 'origin' '{origin}'. "
                f"fix: set extensions.brave-auth.providers.{provider}.origin to a URL such as https://host"
            )
        if parts.scheme == "http" and parts.hostname not in _LOOPBACK_HOSTS:
            raise ValueError(
                f"auth provider '{provider}' allows plain HTTP only for loopback hosts, got '{origin}'. "
                f"fix: use an https origin for extensions.brave-auth.providers.{provider}.origin"
            )
        if parts.path or parts.query or parts.fragment:
            raise ValueError(
                f"auth provider '{provider}' 'origin' must contain only scheme and host, got '{origin}'. "
                f"fix: remove the path from extensions.brave-auth.providers.{provider}.origin"
            )

        path_prefix = str(config.get("path_prefix") or "/").strip()
        if not path_prefix.startswith("/"):
            raise ValueError(
                f"auth provider '{provider}' 'path_prefix' must start with '/', got '{path_prefix}'. "
                f"fix: set extensions.brave-auth.providers.{provider}.path_prefix, for example /api/"
            )
        start_path = str(config.get("start_path") or "/").strip()
        if not start_path.startswith("/"):
            raise ValueError(
                f"auth provider '{provider}' 'start_path' must start with '/', got '{start_path}'. "
                f"fix: set extensions.brave-auth.providers.{provider}.start_path"
            )

        timeout = _timeout(config, provider)
        return cls(
            provider=provider,
            origin=origin,
            start_url=f"{origin}{start_path}",
            path_prefix=path_prefix,
            timeout_seconds=timeout,
            edge_path=Path(str(config.get("edge_path") or _DEFAULT_EDGE_PATH)).expanduser(),
            profile_dir=Path(str(config.get("profile_dir") or _DEFAULT_PROFILE_DIR)).expanduser(),
        )


def _text(config: dict[str, object], key: str, provider: str) -> str:
    value = str(config.get(key) or "").strip()
    if not value:
        raise ValueError(
            f"auth provider '{provider}' is missing '{key}'. "
            f"fix: set extensions.brave-auth.providers.{provider}.{key}"
        )
    return value


def _timeout(config: dict[str, object], provider: str) -> int:
    raw = config.get("timeout_seconds", _DEFAULT_TIMEOUT_SECONDS)
    try:
        value = int(raw)  # type: ignore[call-overload]
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"auth provider '{provider}' 'timeout_seconds' must be an integer, got {raw!r}. "
            f"fix: set extensions.brave-auth.providers.{provider}.timeout_seconds to a value from 1 to 600"
        ) from exc
    if not _MIN_TIMEOUT_SECONDS <= value <= _MAX_TIMEOUT_SECONDS:
        raise ValueError(
            f"auth provider '{provider}' 'timeout_seconds' must be from 1 to 600, got {value}. "
            f"fix: set extensions.brave-auth.providers.{provider}.timeout_seconds to a value from 1 to 600"
        )
    return value
