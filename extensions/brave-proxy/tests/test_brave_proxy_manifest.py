"""Checks that the manifest entry point loads and publishes the declared capabilities."""

from __future__ import annotations

import importlib
from pathlib import Path
from types import SimpleNamespace

import yaml

EXTENSION_ROOT = Path(__file__).resolve().parents[1]


def test_entry_point_publishes_manifest_capabilities() -> None:
    manifest = yaml.safe_load((EXTENSION_ROOT / "extension.yaml").read_text(encoding="utf-8"))
    module_name, class_name = manifest["entry_point"].split(":")
    extension = getattr(importlib.import_module(module_name), class_name)()
    extension.on_initialize({})

    published = extension.provide_services(SimpleNamespace(services={}))

    assert sorted(published) == sorted(manifest["capabilities"])
