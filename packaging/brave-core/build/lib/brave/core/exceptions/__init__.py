"""Core error types shared by BRAVE runtime services."""

from brave.core.exceptions.base import BraveError
from brave.core.exceptions.bus_error import BusError
from brave.core.exceptions.channel_not_found_error import ChannelNotFoundError
from brave.core.exceptions.config_error import ConfigError
from brave.core.exceptions.config_validation_error import ConfigValidationError
from brave.core.exceptions.extension_error import ExtensionError
from brave.core.exceptions.extension_load_error import ExtensionLoadError
from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError
from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.exceptions.serialization_error import SerializationError
from brave.core.exceptions.secret_not_found_error import SecretNotFoundError

__all__ = [
    "BraveError",
    "BusError",
    "ChannelNotFoundError",
    "ConfigError",
    "ConfigValidationError",
    "ExtensionError",
    "ExtensionLoadError",
    "ExtensionNotFoundError",
    "InvalidManifestError",
    "InvalidSecretStoreError",
    "SerializationError",
    "SecretNotFoundError",
]
