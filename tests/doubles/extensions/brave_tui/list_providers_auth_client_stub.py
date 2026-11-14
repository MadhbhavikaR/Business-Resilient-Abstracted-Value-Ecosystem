class ListProvidersAuthClientStub:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def list_providers(self) -> list[str]:
        return ["copilot"]

    def get_access_token(self, provider: str) -> str:
        self.calls.append(provider)
        return "token"
