"""Reads JSON records from a binary stream that uses LF-only framing."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any, BinaryIO

from brave_agents_sdk.harness_protocol_error import HarnessProtocolError


class JsonlLineReader:
    """Yields one parsed JSON object per LF-terminated line.

    Only the byte 0x0A ends a record. Unicode line separators inside JSON
    strings do not split records.

    Args:
        stream: Binary stream, such as a process stdout pipe.
    """

    def __init__(self, stream: BinaryIO) -> None:
        self._stream = stream

    def records(self) -> Iterator[dict[str, Any]]:
        """Yield each record until end of stream.

        Raises:
            HarnessProtocolError: If a line is not a JSON object.
        """
        for raw_line in iter(self._stream.readline, b""):
            text = raw_line.decode("utf-8").rstrip("\r\n")
            if not text.strip():
                continue
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError as error:
                raise HarnessProtocolError(f"invalid JSON record: {error.msg}") from error
            if not isinstance(parsed, dict):
                raise HarnessProtocolError("record is not a JSON object")
            yield parsed
