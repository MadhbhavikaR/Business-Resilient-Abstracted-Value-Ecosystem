"""Send one control request to the running BRAVE TUI."""

from __future__ import annotations

import json
import socket
from pathlib import Path

_TIMEOUT_SECONDS = 60.0


class TuiControlClient:
    """Send a JSON request over the TUI control socket and return the reply."""

    def __init__(self, path: Path) -> None:
        """Store the socket path to connect to."""
        self._path = path

    def send(self, request: dict[str, object]) -> dict[str, object]:
        """Send a request and return the reply.

        Raises:
            RuntimeError: No TUI is running, or the TUI rejected the request.

        """
        if not self._path.exists():
            raise RuntimeError(
                f"no BRAVE TUI is running ({self._path} not found). fix: start BRAVE with `brave` and retry"
            )
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(_TIMEOUT_SECONDS)
            try:
                connection.connect(str(self._path))
            except ConnectionRefusedError as error:
                raise RuntimeError(
                    f"BRAVE TUI socket {self._path} refused the connection. fix: restart BRAVE with `brave`"
                ) from error
            connection.sendall(json.dumps(request).encode() + b"\n")
            connection.shutdown(socket.SHUT_WR)
            chunks: list[bytes] = []
            while chunk := connection.recv(65536):
                chunks.append(chunk)
        reply: dict[str, object] = json.loads(b"".join(chunks))
        if reply.get("ok") is not True:
            raise RuntimeError(str(reply.get("error", "the TUI rejected the request")))
        return reply
