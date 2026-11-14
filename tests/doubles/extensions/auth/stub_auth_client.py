"""Stub auth client that records token requests."""

from __future__ import annotations


class StubAuthClient:
    def __init__(self, providers: tuple[str, ...], token: str = "secret-token-value") -> None:
        self._providers = providers
        self._token = token
        self.calls: list[tuple[str, str | None]] = []

    def provider_names(self) -> tuple[str, ...]:
        return self._providers

    def get_access_token(self, provider: str, env: str | None = None) -> str:
        self.calls.append((provider, env))
        if provider not in self._providers:
            raise ValueError(f"unknown provider {provider!r}")
        return self._token
