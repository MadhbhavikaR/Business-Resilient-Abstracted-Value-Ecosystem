"""Errors raised while loading or resolving platform configuration."""

from brave.core.exceptions.base import BraveError


class ConfigError(BraveError):
    """Raised when a configuration operation cannot be completed."""
