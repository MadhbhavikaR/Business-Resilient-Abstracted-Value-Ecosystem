"""Read and check the ``analysis.yaml`` written by ``webui:analyze``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

_REQUIRED_KEYS = ("start_path", "pages", "transitions", "matched_calls", "unmatched_calls")


class AnalysisReader:
    """Load an analysis file and check that it has the keys the generator needs."""

    @staticmethod
    def read(path: Path) -> dict[str, Any]:
        """Return the analysis mapping, or raise ``ValueError`` with a fix line."""
        if not path.is_file():
            raise ValueError(f"analysis file '{path}' not found. fix: run webui:analyze first")
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            raise ValueError(
                f"analysis file '{path}' is not valid YAML ({error}). fix: rerun webui:analyze"
            ) from error
        if not isinstance(data, dict):
            raise ValueError(f"analysis file '{path}' has no mapping. fix: rerun webui:analyze")
        missing = [key for key in _REQUIRED_KEYS if key not in data]
        if missing:
            raise ValueError(f"analysis file '{path}' lacks {', '.join(missing)}. fix: rerun webui:analyze")
        return data
