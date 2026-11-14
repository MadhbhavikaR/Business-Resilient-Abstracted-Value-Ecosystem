from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError


class _FakeSecretStore:
    def __init__(self, *, accept: bool) -> None:
        self._accept = accept
        self.unlocked = False

    def unlock(self, master_key: str, **_kwargs: object) -> None:
        if not self._accept:
            raise InvalidSecretStoreError("wrong master key")
        self.unlocked = True
