from brave.core.extensions import ExtensionManifest


class Registry:
    def __init__(self, manifests: dict[str, ExtensionManifest]) -> None:
        self._manifests = manifests
        self.remove_calls: list[str] = []

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._manifests.keys())

    def has(self, name: str) -> bool:
        return name in self._manifests

    def get(self, name: str) -> ExtensionManifest:
        return self._manifests[name]

    def remove(self, name: str) -> bool:
        self.remove_calls.append(name)
        if name in self._manifests:
            self._manifests.pop(name)
            return True
        return False
