"""Tests that the SDK version constant matches the packaged SDK metadata."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from brave_core_sdk import SDK_VERSION

_REPO_ROOT = Path(__file__).resolve().parents[2]
_VERSION_LINE = re.compile(r'^version\s*=\s*"([^"]+)"', re.MULTILINE)


def test_sdk_version_matches_packaging_metadata() -> None:
    pyproject = _REPO_ROOT / "packaging" / "brave-core-sdk" / "pyproject.toml"
    if not pyproject.is_file():
        pytest.skip("packaging/brave-core-sdk/pyproject.toml is missing")
    match = _VERSION_LINE.search(pyproject.read_text(encoding="utf-8"))

    assert match is not None
    assert match.group(1) == SDK_VERSION
