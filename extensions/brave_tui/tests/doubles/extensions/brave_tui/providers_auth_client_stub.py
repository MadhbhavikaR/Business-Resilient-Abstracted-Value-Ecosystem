class ProvidersAuthClientStub:
    def __init__(self, providers: dict[str, dict[str, str]]) -> None:
        self._providers = providers
