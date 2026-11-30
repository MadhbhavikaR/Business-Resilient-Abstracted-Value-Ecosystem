"""Immutable response object returned by the HTTP client."""

from __future__ import annotations

import json


class HttpResponse:
    """Holds status, headers and decoded body of one completed request.

    Non-2xx statuses are represented here (see ``ok``); transport failures
    raise errors instead of producing a response. ``content`` holds the body
    bytes as received, and ``text`` holds the body decoded from them.
    """

    def __init__(self, status: int, headers: dict[str, str], text: str, content: bytes) -> None:
        self.status = int(status)
        self.headers = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
        self.text = text
        self.content = content

    @property
    def ok(self) -> bool:
        """True when the status code is 2xx."""
        return 200 <= self.status < 300

    @property
    def json(self):
        """Body decoded as JSON; raises ValueError for non-JSON bodies."""
        try:
            return json.loads(self.text) if self.text else None
        except json.JSONDecodeError as exc:
            raise ValueError(f"response body is not valid JSON: {self.text!r}") from exc

    def __repr__(self) -> str:  # pragma: no cover - debug aid only
        return f"HttpResponse(status={self.status}, ok={self.ok})"
