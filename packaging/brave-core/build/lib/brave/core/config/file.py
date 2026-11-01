"""Loading of configuration layers from YAML or JSON files."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import yaml

from brave.core.exceptions.config_error import ConfigError

_log = logging.getLogger(__name__)


def load_config_file(path: str | Path) -> tuple[str, dict[str, Any]]:
    """Parse a config file into (layer name, flat dotted-key mapping).

    The layer name is the file stem (for example ``"base"`` from
    base.yaml). Nested mappings are flattened to dotted keys; lists and
    scalars stay as leaf values. Raises FileNotFoundError when the file
    is missing and ConfigError for unsupported suffixes or documents that
    are not mappings.
    """
    file = Path(path)
    if not file.is_file():
        raise FileNotFoundError(f"config file not found: {file}")
    text = file.read_text(encoding="utf-8")
    suffix = file.suffix.lower()
    if suffix in (".yaml", ".yml"):
        data = yaml.safe_load(text)
    elif suffix == ".json":
        data = json.loads(text)
    else:
        raise ConfigError(f"unsupported config format: {suffix}")
    if not isinstance(data, dict):
        raise ConfigError(f"config file must contain a mapping: {file}")
    flat = flatten_mapping(data, source=str(file))
    _log.debug("loaded %d keys from config file '%s'", len(flat), file)
    return file.stem, flat


def flatten_mapping(
    data: dict[str, Any], prefix: str = "", source: str = "<mapping>"
) -> dict[str, Any]:
    """Flatten nested mappings into dotted keys; lists/scalars stay leaves.

    ``prefix`` is prepended to every produced key with a dot separator.
    Non-string or empty keys raise ConfigError naming ``source``.
    """
    flat: dict[str, Any] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not key:
            raise ConfigError(f"config keys must be non-empty strings in {source}")
        dotted = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(flatten_mapping(value, dotted, source))
        else:
            flat[dotted] = value
    return flat
