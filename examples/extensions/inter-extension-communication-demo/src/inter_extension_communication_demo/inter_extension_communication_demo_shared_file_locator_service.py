"""Locator service published for the inter-extension communication demo."""

from __future__ import annotations

from inter_extension_communication_demo.inter_extension_communication_demo_file_record import FileRecord


class SharedFileLocatorService:
    """Service published for other extensions that need hello-file metadata."""

    def __init__(self) -> None:
        self._record: FileRecord | None = None

    def update(self, record: FileRecord) -> None:
        self._record = record

    def get_record(self) -> FileRecord:
        if self._record is None:
            raise RuntimeError("shared demo file has not been generated yet")
        return self._record
