"""Tests for the config layer resolver."""

import pytest

from brave.core.config.models import Config
from brave.core.config.resolver import ConfigLayerResolver
from brave.core.exceptions import ConfigError


def test_single_layer_becomes_config_with_source():
    resolver = ConfigLayerResolver()
    config = resolver([("defaults", {"a": 1, "b.c": "x"})])
    assert isinstance(config, Config)
    assert config.get("a") == 1
    assert config.source_of("b.c") == "defaults"


def test_later_layers_override_earlier():
    resolver = ConfigLayerResolver()
    config = resolver(
        [
            ("file:base", {"db.host": "localhost", "log.level": "info"}),
            ("env", {"db.host": "remote"}),
        ]
    )
    assert config.get("db.host") == "remote"
    assert config.source_of("db.host") == "env"
    assert config.get("log.level") == "info"
    assert config.source_of("log.level") == "file:base"


def test_first_seen_position_preserved():
    resolver = ConfigLayerResolver()
    config = resolver(
        [
            ("a", {"z": 1, "m": 2}),
            ("b", {"m": 99, "y": 3}),
        ]
    )
    assert config.keys == ("z", "m", "y")
    assert config.get("m") == 99


def test_empty_layers_give_empty_config():
    resolver = ConfigLayerResolver()
    config = resolver([])
    assert config.keys == ()
    assert config.as_dict() == {}


def test_invalid_layer_names_and_keys_raise():
    resolver = ConfigLayerResolver()
    with pytest.raises(ConfigError, match="layer names"):
        resolver([("", {"a": 1})])
    with pytest.raises(ConfigError, match="invalid key"):
        resolver([("l", {"": 1})])
