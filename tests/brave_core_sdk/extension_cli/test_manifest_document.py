"""Tests for manifest discovery and parsing."""

from __future__ import annotations

import json
from pathlib import Path

from brave_core_sdk.extension_cli.manifest_document import find_manifest, read_manifest_document


def test_find_manifest_prefers_yaml_names(tmp_path: Path) -> None:
    (tmp_path / "extension.json").write_text("{}", encoding="utf-8")
    (tmp_path / "extension.yaml").write_text("{}", encoding="utf-8")

    found = find_manifest(tmp_path)

    assert found is not None
    assert found.name == "extension.yaml"


def test_find_manifest_returns_none_when_absent(tmp_path: Path) -> None:
    assert find_manifest(tmp_path) is None


def test_read_manifest_document_parses_yaml(tmp_path: Path) -> None:
    path = tmp_path / "extension.yaml"
    path.write_text('name: my-extension\nversion: "1.0.0"\n', encoding="utf-8")

    assert read_manifest_document(path) == {"name": "my-extension", "version": "1.0.0"}


def test_read_manifest_document_parses_json(tmp_path: Path) -> None:
    path = tmp_path / "extension.json"
    path.write_text(json.dumps({"name": "my-extension"}), encoding="utf-8")

    assert read_manifest_document(path) == {"name": "my-extension"}
