class UpdateNotifierStub:
    def __init__(self, actions: list[object] | None = None) -> None:
        self._actions: list[object] = actions or []
        self.repository = ""
        self.check_called = False
        self.extension_versions: object = None

    def set_repository(self, repository: str) -> None:
        self.repository = repository

    def check(
        self,
        current_cli_version: object,
        extension_versions: object,
        http_client: object = None,
    ) -> list[object]:
        self.check_called = True
        self.extension_versions = extension_versions
        return list(self._actions)
