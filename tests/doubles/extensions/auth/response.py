"""Fake HTTP response for the auth client tests."""

from __future__ import annotations


class Response:
    def __init__(self, status: int, payload: dict[str, object] | None = None) -> None:
        self.status = status
        self.text = str(payload)
        self.json = payload or {}
