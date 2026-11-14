class CancelledAuthClientStub:
    def __init__(self) -> None:
        self._providers = {"copilot": {"flow": "authorization_header"}}

    def get_access_token(self, provider: str) -> str:
        raise ValueError(f"auth configuration cancelled for provider '{provider}'")
