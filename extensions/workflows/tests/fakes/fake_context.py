class FakeContext:
    def __init__(self, services: dict[str, object]) -> None:
        self.services = services
