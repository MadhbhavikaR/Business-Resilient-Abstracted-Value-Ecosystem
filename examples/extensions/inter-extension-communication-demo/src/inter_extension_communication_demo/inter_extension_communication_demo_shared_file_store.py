"""Shared file store for the inter-extension communication demo."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from inter_extension_communication_demo.inter_extension_communication_demo_file_record import FileRecord
from inter_extension_communication_demo.inter_extension_communication_demo_writer_settings import (
    WriterSettings,
)


class SharedFileStore:
    """Storage abstraction that writes and reads one deterministic JSON file."""

    def __init__(self, home_directory: Path, settings: WriterSettings) -> None:
        self._home_directory = home_directory
        self._settings = settings

    def write(self) -> FileRecord:
        output_dir = self._home_directory / self._settings.relative_output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / self._settings.file_name
        payload = {
            "message": self._settings.message,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "producer": "inter-extension-communication-demo",
        }
        encoded = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        target.write_bytes(encoded)
        digest = hashlib.sha256(encoded).hexdigest()
        return FileRecord(path=target, content=payload, sha256=digest)
