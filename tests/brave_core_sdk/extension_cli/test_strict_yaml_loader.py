"""Tests for the strict YAML loader that rejects duplicate mapping keys."""

from __future__ import annotations

import pytest
import yaml

from brave_core_sdk.extension_cli.duplicate_yaml_key_error import DuplicateYamlKeyError
from brave_core_sdk.extension_cli.strict_yaml_loader import load_strict_yaml


def test_valid_yaml_loads_like_safe_load() -> None:
    text = "name: my-extension\nversion: 1.0.0\nitems:\n  - a\n  - b\n"

    assert load_strict_yaml(text) == yaml.safe_load(text)


def test_duplicate_top_level_key_raises_with_both_lines() -> None:
    text = "name: first\nversion: 1.0.0\nname: second\n"

    with pytest.raises(DuplicateYamlKeyError) as info:
        load_strict_yaml(text)

    assert info.value.key == "name"
    assert info.value.line == 3
    assert info.value.first_line == 1


def test_duplicate_nested_key_is_detected() -> None:
    text = "outer:\n  inner: 1\n  inner: 2\n"

    with pytest.raises(DuplicateYamlKeyError) as info:
        load_strict_yaml(text)

    assert info.value.key == "inner"
    assert info.value.line == 3


def test_same_key_in_sibling_mappings_is_allowed() -> None:
    text = "first:\n  value: 1\nsecond:\n  value: 2\n"

    assert load_strict_yaml(text) == {"first": {"value": 1}, "second": {"value": 2}}


def test_merge_key_is_not_a_duplicate() -> None:
    text = "base: &base\n  a: 1\nchild:\n  <<: *base\n  b: 2\n"

    assert load_strict_yaml(text)["child"] == {"a": 1, "b": 2}


def test_invalid_yaml_still_raises_yaml_error() -> None:
    with pytest.raises(yaml.YAMLError):
        load_strict_yaml("name: [unclosed\n")


def test_duplicate_key_error_is_a_yaml_error() -> None:
    assert issubclass(DuplicateYamlKeyError, yaml.YAMLError)
