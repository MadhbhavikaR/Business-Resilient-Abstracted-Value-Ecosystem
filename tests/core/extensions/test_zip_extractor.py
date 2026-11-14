"""Tests for unpacking zip: extension archives."""

from __future__ import annotations

from pathlib import Path
import zipfile

import pytest

from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.zip_extractor import ExtensionZipExtractor


def _write_zip(path: Path, entries: dict[str, str]) -> Path:
    with zipfile.ZipFile(path, "w") as bundle:
        for name, content in entries.items():
            bundle.writestr(name, content)
    return path


def test_extract_returns_prefixed_project_folder(tmp_path: Path) -> None:
    archive = _write_zip(
        tmp_path / "demo-1.0.0.zip",
        {"demo-1.0.0/extension.yaml": "name: demo\n", "demo-1.0.0/src/demo/__init__.py": ""},
    )

    root = ExtensionZipExtractor.extract(archive)

    assert (root / "extension.yaml").is_file()
    assert (root / "src" / "demo" / "__init__.py").is_file()


def test_extract_replaces_previous_extraction(tmp_path: Path) -> None:
    archive = _write_zip(tmp_path / "demo.zip", {"extension.yaml": "name: demo\n"})
    first = ExtensionZipExtractor.extract(archive)
    (first / "stale.txt").write_text("old", encoding="utf-8")

    second = ExtensionZipExtractor.extract(archive)

    assert second == first
    assert not (second / "stale.txt").exists()


def test_extract_rejects_archive_without_manifest(tmp_path: Path) -> None:
    archive = _write_zip(tmp_path / "bad.zip", {"src/readme.txt": "no manifest"})

    with pytest.raises(InvalidManifestError, match="no extension manifest"):
        ExtensionZipExtractor.extract(archive)


def test_extract_rejects_non_zip_file(tmp_path: Path) -> None:
    archive = tmp_path / "not-a-zip.zip"
    archive.write_text("plain text", encoding="utf-8")

    with pytest.raises(InvalidManifestError, match="not a valid zip archive"):
        ExtensionZipExtractor.extract(archive)


def test_extract_rejects_entries_that_escape_folder(tmp_path: Path) -> None:
    archive = _write_zip(tmp_path / "evil.zip", {"../escape.txt": "x", "extension.yaml": "a"})

    with pytest.raises(InvalidManifestError, match="escapes the extraction folder"):
        ExtensionZipExtractor.extract(archive)
