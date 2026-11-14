from brave.core.extensions import ExtensionContract


class StubExtension(ExtensionContract):
    def __init__(self) -> None:
        super().__init__(name="stub")
