"""Tests that the manifest capability matches the service the extension exports."""

from __future__ import annotations

from pathlib import Path

import yaml

from brave_workflows.brave_workflows_extension import _SERVICE_NAME

_MANIFEST = Path(__file__).resolve().parents[2] / "extension.yaml"


def test_manifest_capabilities_match_exported_service_name() -> None:
    manifest = yaml.safe_load(_MANIFEST.read_text(encoding="utf-8"))
    assert manifest["capabilities"] == [_SERVICE_NAME, "interaction.request"]
