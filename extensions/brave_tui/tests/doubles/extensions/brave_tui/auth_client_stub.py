class AuthClientStub:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self._providers = {"copilot": {"flow": "device_code"}}

    def get_access_token(self, provider: str) -> str:
        self.calls.append(provider)
        return "token"
