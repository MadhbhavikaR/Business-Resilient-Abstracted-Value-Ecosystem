"""HTTP transport gateway for auth client request delegation."""

from __future__ import annotations

AUTH_CALLER = "brave-auth"


class OAuthHttpGateway:
    """Delegates auth HTTP requests through the provided client."""

    def __init__(self, http_client: object) -> None:
        self._http_client = http_client

    def request(self, method: str, target: str, **kwargs: object) -> object:
        return self._http_client.request(method, target, caller=AUTH_CALLER, **kwargs)

    def post(self, target: str, **kwargs: object) -> object:
        return self._http_client.request("POST", target, caller=AUTH_CALLER, **kwargs)
