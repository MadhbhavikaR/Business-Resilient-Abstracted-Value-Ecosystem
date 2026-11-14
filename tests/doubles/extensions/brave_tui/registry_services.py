class _RegistryServices:
    """Minimal engine service registry stub exposing the extension registry."""

    def __init__(self, registry: object) -> None:
        self._registry = registry

    def __contains__(self, key: str) -> bool:
        return key == "engine.registry"

    def get(self, key: str) -> object:
        if key != "engine.registry":
            raise KeyError(key)
        return self._registry
