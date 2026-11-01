"""Raised when configuration values fail schema validation."""

from brave.core.exceptions.config_error import ConfigError


class ConfigValidationError(ConfigError):
    """Raised when one or more configuration values violate the schema."""
