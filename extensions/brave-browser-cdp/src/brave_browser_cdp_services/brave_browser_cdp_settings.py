"""Validated settings for the brave-browser-cdp extension."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

_REQUIRED_KEYS = (
    "browser",
    "browser_path",
    "cdp_port",
    "profile_dir",
    "capture_timeout_seconds",
    "auth_provider",
    "auth_env",
)
_BROWSERS = ("auto", "edge", "chrome", "brave")


@dataclass(frozen=True)
class BraveBrowserCdpSettings:
    """Settings read from ``extensions.brave-browser-cdp`` in the config."""

    browser: str
    browser_path: Path | None
    cdp_port: int
    profile_dir: Path
    capture_timeout_seconds: int
    auth_provider: str
    auth_env: str

    @classmethod
    def from_mapping(cls, config: Mapping[str, object]) -> BraveBrowserCdpSettings:
        """Validate the settings mapping and build the settings.

        Raises:
            ValueError: A key is missing or has an invalid value.
        """
        missing = [key for key in _REQUIRED_KEYS if key not in config]
        if missing:
            raise ValueError(
                f"brave-browser-cdp settings missing {', '.join(missing)}. "
                "fix: set them in extensions.brave-browser-cdp"
            )
        browser = _text(config, "browser")
        if browser not in _BROWSERS:
            raise ValueError(
                f"browser must be one of {', '.join(_BROWSERS)}. fix: set browser in config.yaml"
            )
        port = config["cdp_port"]
        if not _is_int(port) or not 1024 <= port <= 65535:
            raise ValueError(
                "cdp_port must be an integer from 1024 to 65535. fix: set cdp_port in config.yaml"
            )
        timeout = config["capture_timeout_seconds"]
        if not _is_int(timeout) or not 1 <= timeout <= 300:
            raise ValueError(
                "capture_timeout_seconds must be an integer from 1 to 300. fix: set it in config.yaml"
            )
        return cls(
            browser=browser,
            browser_path=_optional_path(config, "browser_path"),
            cdp_port=port,
            profile_dir=Path(_text(config, "profile_dir")).expanduser(),
            capture_timeout_seconds=timeout,
            auth_provider=_text(config, "auth_provider", allow_empty=True),
            auth_env=_text(config, "auth_env", allow_empty=True),
        )


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _optional_path(config: Mapping[str, object], key: str) -> Path | None:
    text = _text(config, key, allow_empty=True)
    return Path(text).expanduser() if text else None


def _text(config: Mapping[str, object], key: str, allow_empty: bool = False) -> str:
    value = config[key]
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"{key} must be a non-empty text value. fix: set {key} in config.yaml")
    return value.strip()
