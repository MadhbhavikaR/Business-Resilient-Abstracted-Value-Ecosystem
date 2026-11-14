"""Locate and read extension manifest files for the developer tooling."""

from __future__ import annotations

import json
from pathlib import Path

from brave_core_sdk.extension_cli.strict_yaml_loader import load_strict_yaml

MANIFEST_NAMES: tuple[str, ...] = ("extension.yaml", "extension.yml", "extension.json")


def find_manifest(root: Path) -> Path | None:
    """Return the manifest file in ``root``, or ``None`` when there is none."""
    for name in MANIFEST_NAMES:
        candidate = root / name
        if candidate.is_file():
            return candidate
    return None


def read_manifest_document(path: Path) -> object:
    """Parse a manifest file into plain Python data without validating it.

    Raises:
        yaml.YAMLError: If a YAML manifest is not parseable.
        json.JSONDecodeError: If a JSON manifest is not parseable.

    """
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return json.loads(text)
    return load_strict_yaml(text)
