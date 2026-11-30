"""Loading of configuration layers from YAML or JSON files."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import yaml

from brave.core.exceptions.config_error import ConfigError

_log = logging.getLogger(__name__)


class ConfigFileLayerLoader:
    """Parse a config file into a named flat dotted-key mapping."""

    def __call__(self, path: str | Path) -> tuple[str, dict[str, Any]]:
        file = Path(path)
        if not file.is_file():
            raise ConfigError(
                f"config file not found: {file}. fix: pass an existing .yaml or .json file to --config"
            )

        data = self._parse_document(file)
        if not isinstance(data, dict):
            raise ConfigError(f"config file must contain a mapping: {file}")

        flat = self._flatten_mapping(data, source=str(file))
        _log.debug("loaded %d keys from config file '%s'", len(flat), file)
        return file.stem, flat

    def _parse_document(self, file: Path) -> Any:
        text = file.read_text(encoding="utf-8")
        suffix = file.suffix.lower()
        if suffix in (".yaml", ".yml"):
            return yaml.safe_load(text)
        if suffix == ".json":
            return json.loads(text)
        raise ConfigError(f"unsupported config format: {suffix}")

    def _flatten_mapping(
        self,
        data: dict[str, Any],
        prefix: str = "",
        source: str = "<mapping>",
    ) -> dict[str, Any]:
        flat: dict[str, Any] = {}
        for key, value in data.items():
            if not isinstance(key, str) or not key:
                raise ConfigError(f"config keys must be non-empty strings in {source}")
            dotted = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                flat.update(self._flatten_mapping(value, dotted, source))
            else:
                flat[dotted] = value
        return flat


load_config_file = ConfigFileLayerLoader()
