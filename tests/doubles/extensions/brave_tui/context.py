from brave.engine.services import ServiceRegistry


class Context:
    def __init__(self, services: ServiceRegistry) -> None:
        self.services = services
