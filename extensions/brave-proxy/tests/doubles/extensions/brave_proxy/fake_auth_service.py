"""Fake auth service that records each request for brave-proxy tests."""

from __future__ import annotations

from doubles.extensions.brave_proxy.fake_auth_response import FakeAuthResponse


class FakeAuthService:
    def __init__(self, providers: tuple[str, ...] = ("corp",), ok: bool = True, status: int = 200) -> None:
        self._providers = providers
        self._ok = ok
        self._status = status
        self.requests: list[tuple[str, str, str]] = []

    def provider_names(self) -> tuple[str, ...]:
        return self._providers

    def request(self, provider: str, method: str, target: str = "", **kwargs) -> FakeAuthResponse:
        self.requests.append((provider, method, target))
        return FakeAuthResponse(self._ok, self._status)
