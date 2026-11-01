"""In-memory BRAVE runtime log capture for TUI surfaces."""

from __future__ import annotations

from collections import deque
from datetime import datetime
import logging
import threading


class RuntimeLogStore:
    """Captures in-memory runtime activity entries for TUI surfaces."""

    _records: deque[dict[str, str]] | None = None
    _lock = threading.Lock()
    _LEVELS = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "WARN": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }

    def __init__(self, max_entries: int = 2000) -> None:
        self._max_entries = max(1, int(max_entries))
        self._ensure_record_buffer()

    def list_items(self) -> list[dict[str, str]]:
        with self._lock:
            records = self._records or deque()
            return [dict(item) for item in records]

    def append_runtime_entry(
        self,
        logger: str,
        message: str,
        level: str = "INFO",
    ) -> None:
        created = datetime.now().astimezone()
        entry = {
            "timestamp": created.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "level": str(level or "INFO"),
            "logger": str(logger or "brave.tui.runtime"),
            "message": str(message),
        }
        with self._lock:
            records = self._records
            if records is None:
                return
            records.append(entry)
        logger_obj = logging.getLogger(entry["logger"])
        level_value = self._LEVELS.get(entry["level"].upper(), logging.INFO)
        logger_obj.log(level_value, entry["message"])

    def _ensure_record_buffer(self) -> None:
        with self._lock:
            if self._records is None:
                self._records = deque(maxlen=self._max_entries)
