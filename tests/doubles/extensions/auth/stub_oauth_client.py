"""Stub OAuth client that records its constructor arguments."""

from __future__ import annotations


class StubOAuthClient:
    def __init__(
        self,
        http_client: object,
        secrets_store: object,
        section: dict[str, object],
        ui: object,
    ) -> None:
        self.http_client = http_client
        self.secrets_store = secrets_store
        self.section = section
        self.ui = ui
