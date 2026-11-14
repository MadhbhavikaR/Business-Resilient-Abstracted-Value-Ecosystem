"""Fake device flow client that prints a code and returns a token."""

from __future__ import annotations


class FakeDeviceFlowClient:
    def __init__(self, _provider_config: dict[str, object]) -> None:
        pass

    def initiate_flow(self) -> dict[str, object]:
        return {"message": "use code ABCD-1234", "app": object(), "interval": 0.0}

    def acquire_token(
        self,
        _state: dict[str, object],
        timeout: float = 1800.0,
        is_cancelled: object = None,
    ) -> dict[str, object]:
        del timeout, is_cancelled
        return {"access_token": "dt-1", "expires_in": 3600}
