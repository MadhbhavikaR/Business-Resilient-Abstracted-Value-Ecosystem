"""Connection pool settings for one caller extension."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from brave_http_client.brave_http_client_bool_value import HttpBoolValue


@dataclass(frozen=True)
class HttpPoolSettings:
    """Pool settings read from the ``extensions.<caller>`` config section.

    ``max_connections`` limits the connections per host for one caller.
    ``idle_timeout_seconds`` sets how long an unused pool stays open.
    """

    enabled: bool = True
    max_connections: int = 10
    idle_timeout_seconds: float = 60.0

    def __post_init__(self) -> None:
        if self.max_connections < 1:
            raise ValueError(
                f"http_pool_max_connections must be 1 or more, got {self.max_connections}. "
                "fix: set extensions.<caller>.http_pool_max_connections to 1 or more"
            )
        if self.idle_timeout_seconds < 0:
            raise ValueError(
                f"http_pool_idle_timeout_seconds must be 0 or more, got {self.idle_timeout_seconds}. "
                "fix: set extensions.<caller>.http_pool_idle_timeout_seconds to 0 or more"
            )

    @classmethod
    def from_section(cls, section: dict[str, Any]) -> HttpPoolSettings:
        defaults = cls()
        return cls(
            enabled=HttpBoolValue.coerce(
                section.get("http_pool_enabled"), defaults.enabled, "http_pool_enabled"
            ),
            max_connections=cls._number(
                section.get("http_pool_max_connections", defaults.max_connections),
                "http_pool_max_connections",
                int,
            ),
            idle_timeout_seconds=cls._number(
                section.get("http_pool_idle_timeout_seconds", defaults.idle_timeout_seconds),
                "http_pool_idle_timeout_seconds",
                float,
            ),
        )

    @staticmethod
    def _number(value: object, name: str, cast: type) -> Any:
        try:
            return cast(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"{name} must be a number, got {value!r}. fix: set {name} to a number in extensions.<caller>"
            ) from exc
