"""Tests for the config file layer loader."""

import json

import pytest

from brave.core.config.file import ConfigFileLayerLoader
from brave.core.exceptions import ConfigError


def test_yaml_nested_flattened_with_stem_name(tmp_path):
    path = tmp_path / "base.yaml"
    path.write_text("db:\n  host: localhost\n  port: 5432\nlog:\n  level: info\nname: brave\n")
    loader = ConfigFileLayerLoader()
    layer, flat = loader(path)
    assert layer == "base"
    assert flat == {
        "db.host": "localhost",
        "db.port": 5432,
        "log.level": "info",
        "name": "brave",
    }


def test_yml_suffix_and_json(tmp_path):
    yml = tmp_path / "prod.yml"
    yml.write_text("a: 1\n")
    loader = ConfigFileLayerLoader()
    assert loader(yml) == ("prod", {"a": 1})

    jsn = tmp_path / "extra.json"
    jsn.write_text(json.dumps({"db": {"host": "remote"}}))
    layer, flat = loader(jsn)
    assert layer == "extra"
    assert flat == {"db.host": "remote"}


def test_lists_stay_as_leaf_values(tmp_path):
    path = tmp_path / "base.yaml"
    path.write_text("extensions:\n  - catalog\n  - lineage\n")
    loader = ConfigFileLayerLoader()
    _, flat = loader(path)
    assert flat == {"extensions": ["catalog", "lineage"]}


def test_missing_file_raises(tmp_path):
    loader = ConfigFileLayerLoader()
    with pytest.raises(FileNotFoundError, match="not found"):
        loader(tmp_path / "nope.yaml")


def test_unsupported_suffix_raises(tmp_path):
    path = tmp_path / "base.txt"
    path.write_text("a: 1")
    loader = ConfigFileLayerLoader()
    with pytest.raises(ConfigError, match="unsupported config format"):
        loader(path)


def test_non_mapping_document_raises(tmp_path):
    loader = ConfigFileLayerLoader()
    yaml_list = tmp_path / "list.yaml"
    yaml_list.write_text("- a\n- b\n")
    with pytest.raises(ConfigError, match="must contain a mapping"):
        loader(yaml_list)

    empty = tmp_path / "empty.yaml"
    empty.write_text("# nothing\n")
    with pytest.raises(ConfigError, match="must contain a mapping"):
        loader(empty)


def test_accepts_str_paths(tmp_path):
    path = tmp_path / "base.yaml"
    path.write_text("a: 1\n")
    loader = ConfigFileLayerLoader()
    layer, flat = loader(str(path))
    assert (layer, flat) == ("base", {"a": 1})
