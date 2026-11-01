"""HTTP transport gateway for auth client request delegation."""

from __future__ import annotations


class OAuthHttpGateway:
    """Delegates auth HTTP requests through the provided client."""

    def __init__(self, http_client: object) -> None:
        self._http_client = http_client

    def request(self, method: str, target: str, **kwargs):  # noqa: ANN003, ANN201
        return self._http_client.request(method, target, **kwargs)

    def post(self, target: str, **kwargs):  # noqa: ANN003, ANN201
        return self._http_client.request("POST", target, **kwargs)
