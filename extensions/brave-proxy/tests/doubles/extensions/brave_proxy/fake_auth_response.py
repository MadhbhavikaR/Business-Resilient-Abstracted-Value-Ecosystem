"""Fake auth response for brave-proxy tests."""

from __future__ import annotations


class FakeAuthResponse:
    def __init__(self, ok: bool, status: int) -> None:
        self.ok = ok
        self.status = status
