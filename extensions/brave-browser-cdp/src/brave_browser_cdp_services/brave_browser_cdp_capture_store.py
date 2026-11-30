"""Read and write the capture.json file."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CAPTURE_FILE_NAME = "capture.json"


class CaptureStore:
    """Persist one capture as ``capture.json`` inside a capture directory."""

    @staticmethod
    def write(output_dir: Path, data: dict[str, Any]) -> Path:
        """Write the capture data and return the file path.

        Raises:
            RuntimeError: The file cannot be written.
        """
        target = output_dir / CAPTURE_FILE_NAME
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        except OSError as error:
            raise RuntimeError(
                f"cannot write {target}: {error}. fix: verify write access to the output folder"
            ) from error
        return target

    @staticmethod
    def read(capture_dir: Path) -> dict[str, Any]:
        """Read the capture data from a capture directory.

        Raises:
            ValueError: The file is missing or is not a capture.
        """
        source = capture_dir / CAPTURE_FILE_NAME
        if not source.is_file():
            raise ValueError(f"{CAPTURE_FILE_NAME} not found in {capture_dir}. fix: run webui:capture first")
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"{source} cannot be read: {error}. fix: run webui:capture again") from error
        if not isinstance(data, dict) or not isinstance(data.get("pages"), list):
            raise ValueError(f"{source} is not a capture file. fix: run webui:capture again")
        return data
