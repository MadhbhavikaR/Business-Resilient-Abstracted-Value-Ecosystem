"""Records each request and answers with a fixed sequence of responses."""

from __future__ import annotations

from doubles.extensions.brave_auth.response import Response


class RecordingHttp:
    def __init__(self, responses: list[Response]) -> None:
        self._responses = list(responses)
        self.calls: list[tuple[str, str, dict[str, object]]] = []

    def request(self, method: str, target: str, **kwargs: object) -> Response:
        headers = dict(kwargs.get("headers") or {})
        self.calls.append((method, target, {**kwargs, "headers": headers}))
        return self._responses.pop(0)
