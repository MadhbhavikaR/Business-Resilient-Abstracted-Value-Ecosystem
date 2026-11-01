"""Tests for the environment config layer loader."""

from brave.core.config.env import EnvironmentLayer


def test_maps_prefixed_variables_to_dotted_keys():
    environ = {
        "BRAVE_LOG_LEVEL": "debug",
        "BRAVE_DB__HOST": "remote",
        "BRAVE_DB_HOST2": "other",
        "PATH": "/usr/bin",
    }
    layer = EnvironmentLayer()
    assert layer(environ=environ) == {
        "db.host": "remote",
        "db.host2": "other",
        "log.level": "debug",
    }


def test_single_underscore_parts_become_dots():
    environ = {"BRAVE_DB_HOST": "localhost"}
    layer = EnvironmentLayer()
    assert layer(environ=environ) == {"db.host": "localhost"}


def test_values_stay_raw_strings_and_order_is_sorted():
    environ = {"BRAVE_B__X": "1", "BRAVE_A": "2"}
    layer_loader = EnvironmentLayer()
    layer = layer_loader(environ=environ)
    assert list(layer) == ["a", "b.x"]
    assert layer["b.x"] == "1"


def test_non_prefixed_and_bare_prefix_ignored():
    environ = {"BRAVE": "yes", "OTHER_A_B": "3"}
    layer = EnvironmentLayer()
    assert layer(environ=environ) == {}


def test_custom_prefix():
    environ = {"APP_MODE": "test", "BRAVE_MODE": "prod"}
    layer = EnvironmentLayer()
    assert layer(prefix="APP", environ=environ) == {"mode": "test"}


def test_reads_os_environ_by_default(monkeypatch):
    monkeypatch.setenv("BRAVE_LOG_LEVEL", "warn")
    monkeypatch.delenv("PATH", raising=False)
    layer_loader = EnvironmentLayer()
    layer = layer_loader()
    assert layer.get("log.level") == "warn"
