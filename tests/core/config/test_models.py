"""Tests for the resolved Config model."""

import dataclasses

import pytest

from brave.core.config import Config


def _config():
    return Config(
        values={
            "db.host": "localhost",
            "db.port": 5432,
            "log.level": "info",
            "name": "brave",
        },
        sources={
            "db.host": "env",
            "db.port": "file:base.yaml",
            "log.level": "defaults",
            "name": "cli",
        },
    )


def test_get_returns_value_and_default():
    config = _config()
    assert config.get("db.host") == "localhost"
    assert config.get("missing") is None
    assert config.get("missing", "fallback") == "fallback"
    assert config.get("name", "x") == "brave"


def test_has_and_keys():
    config = _config()
    assert config.has("db.port")
    assert not config.has("db.user")
    assert config.keys == ("db.host", "db.port", "log.level", "name")


def test_source_of_reports_winning_layer():
    config = _config()
    assert config.source_of("db.host") == "env"
    assert config.source_of("missing") is None


def test_as_dict_rebuilds_nested_structure():
    config = _config()
    assert config.as_dict() == {
        "db": {"host": "localhost", "port": 5432},
        "log": {"level": "info"},
        "name": "brave",
    }


def test_as_dict_conflict_leaf_and_parent():
    first = Config(values={"a": 1, "a.b": 2})
    second = Config(values={"a.b": 2, "a": 1})
    with pytest.raises(ValueError, match="conflict"):
        first.as_dict()
    with pytest.raises(ValueError, match="conflict"):
        second.as_dict()


def test_config_is_immutable():
    config = _config()
    with pytest.raises(dataclasses.FrozenInstanceError):
        config.values = {"name": "mutated"}  # type: ignore[misc]


def test_section_returns_prefixed_keys_stripped():
    config = _config()
    assert config.section("db") == {"host": "localhost", "port": 5432}


def test_section_unknown_prefix_is_empty():
    config = _config()
    assert config.section("other") == {}


def test_section_rejects_empty_or_non_string_prefix():
    config = _config()
    with pytest.raises(ValueError, match="non-empty"):
        config.section("")
    with pytest.raises(ValueError, match="non-empty"):
        config.section(None)  # type: ignore[arg-type]
