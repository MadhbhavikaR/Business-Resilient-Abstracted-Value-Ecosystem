from __future__ import annotations

from brave_http_client.brave_http_client_http_response import HttpResponse


class StubHttpClient:
    """Records each call, with the caller name as a keyword argument."""

    def __init__(self, response: HttpResponse) -> None:
        self._response = response
        self.calls: list[tuple[str, str, dict[str, object]]] = []

    def get(self, path: str = "", **kwargs) -> HttpResponse:
        self.calls.append(("GET", path, kwargs))
        return self._response

    def request(self, method: str, path: str = "", **kwargs) -> HttpResponse:
        self.calls.append((method, path, kwargs))
        return self._response
