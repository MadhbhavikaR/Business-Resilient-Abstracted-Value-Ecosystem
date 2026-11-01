"""Tests for extension discovery."""

from pathlib import Path

import pytest

from brave.core.extensions import ExtensionManifest, discover_extensions
from brave.core.exceptions import InvalidManifestError


def _write_manifest(directory: Path, name: str = "catalog", extra: str = "") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    manifest_file = directory / "extension.yaml"
    manifest_file.write_text(f"name: {name}\n{extra}")
    return manifest_file


def test_discover_from_directories(tmp_path):
    _write_manifest(tmp_path / "catalog", name="catalog")
    _write_manifest(
        tmp_path / "lineage", name="lineage", extra="capabilities:\n  - lineage.build\n"
    )
    manifests = discover_extensions([tmp_path / "catalog", tmp_path / "lineage"])
    assert [m.name for m in manifests] == ["catalog", "lineage"]
    by_name = {m.name: m for m in manifests}
    assert by_name["lineage"].capabilities == ("lineage.build",)


def test_discover_from_files_and_directories_mixed(tmp_path):
    directory_manifest = _write_manifest(tmp_path / "tui", name="tui")
    standalone = tmp_path / "standalone.yaml"
    standalone.write_text("name: reports\n")
    manifests = discover_extensions([directory_manifest, standalone])
    assert [m.name for m in manifests] == ["reports", "tui"]


def test_directory_without_manifest_is_skipped(tmp_path):
    empty = tmp_path / "empty-ext"
    empty.mkdir()
    real = _write_manifest(tmp_path / "catalog", name="catalog")
    manifests = discover_extensions([empty, real])
    assert [m.name for m in manifests] == ["catalog"]


def test_missing_path_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="does not exist"):
        discover_extensions([tmp_path / "nope"])


def test_duplicate_names_rejected(tmp_path):
    first = _write_manifest(tmp_path / "one", name="same")
    second = _write_manifest(tmp_path / "two", name="same")
    with pytest.raises(InvalidManifestError, match="duplicate extension name 'same'"):
        discover_extensions([first, second])


def test_results_sorted_by_name_regardless_of_input_order(tmp_path):
    zeta = _write_manifest(tmp_path / "zeta", name="zeta")
    alpha = _write_manifest(tmp_path / "alpha", name="alpha")
    manifests = discover_extensions([zeta, alpha])
    assert [m.name for m in manifests] == ["alpha", "zeta"]


def test_accepts_str_paths(tmp_path):
    directory_manifest = _write_manifest(tmp_path / "catalog", name="catalog")
    manifests = discover_extensions([str(directory_manifest)])
    assert isinstance(manifests[0], ExtensionManifest)


def test_directory_scan_is_recursive(tmp_path):
    nested = tmp_path / "plugins" / "lineage"
    nested.mkdir(parents=True)
    (nested / "extension.yaml").write_text("name: lineage\n")
    catalog = tmp_path / "catalog"
    catalog.mkdir()
    (catalog / "extension.yml").write_text("name: catalog\n")
    manifests = discover_extensions([tmp_path])
    assert [m.name for m in manifests] == ["catalog", "lineage"]


def test_recursive_scan_duplicate_names_rejected(tmp_path):
    first = tmp_path / "a" / "ext1"
    second = tmp_path / "b" / "ext2"
    for directory in (first, second):
        directory.mkdir(parents=True)
        (directory / "extension.yaml").write_text("name: same\n")
    with pytest.raises(InvalidManifestError, match="duplicate extension name 'same'"):
        discover_extensions([tmp_path])
