"""Tests for the core exception hierarchy."""

from brave.core.exceptions import (
    BraveError,
    BusError,
    ChannelNotFoundError,
    ConfigError,
    ConfigValidationError,
    ExtensionError,
    ExtensionLoadError,
    ExtensionNotFoundError,
    InvalidManifestError,
    SerializationError,
)


def test_hierarchy():
    assert issubclass(BraveError, Exception)
    assert issubclass(BusError, BraveError)
    assert issubclass(ChannelNotFoundError, BusError)
    assert issubclass(SerializationError, BraveError)
    assert issubclass(ExtensionError, BraveError)
    assert issubclass(ExtensionNotFoundError, ExtensionError)
    assert issubclass(InvalidManifestError, ExtensionError)
    assert issubclass(ExtensionLoadError, ExtensionError)
    assert issubclass(ConfigError, BraveError)
    assert issubclass(ConfigValidationError, ConfigError)


def test_errors_carry_messages():
    error = ChannelNotFoundError("channel 'results' does not exist")
    assert str(error) == "channel 'results' does not exist"
    missing = ExtensionNotFoundError("extension 'catalog' is not registered")
    assert str(missing) == "extension 'catalog' is not registered"
