"""Background reader that moves JSON records from a process stream to a queue."""

from __future__ import annotations

import logging
import queue
import threading
from typing import Any, BinaryIO

from brave_agents_sdk.jsonl_line_reader import JsonlLineReader

_logger: logging.Logger = logging.getLogger(__name__)
RECORD_END = object()


class RecordPump:
    """Reads records on a daemon thread so the caller can apply timeouts.

    The queue holds parsed records, then one ``RECORD_END`` marker, or an
    exception instance when the stream is malformed.

    Args:
        stream: Binary stdout of a harness process.
    """

    def __init__(self, stream: BinaryIO) -> None:
        self._reader = JsonlLineReader(stream)
        self._queue: queue.Queue[Any] = queue.Queue()
        self._thread = threading.Thread(target=self._run, name="harness-stdout", daemon=True)

    def start(self) -> None:
        """Start reading in the background."""
        self._thread.start()

    def next_item(self, timeout: float) -> Any:
        """Return the next record, ``RECORD_END``, or an exception.

        Args:
            timeout: Seconds to wait before raising ``queue.Empty``.

        Raises:
            queue.Empty: If nothing arrives within the timeout.
        """
        return self._queue.get(timeout=timeout)

    def _run(self) -> None:
        try:
            for record in self._reader.records():
                self._queue.put(record)
        except Exception as error:
            _logger.exception("harness stdout reader failed")
            self._queue.put(error)
        finally:
            self._queue.put(RECORD_END)
