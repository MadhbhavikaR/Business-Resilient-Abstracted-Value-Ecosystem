import threading


class ThreadedAuthClientStub:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self._providers = {"copilot": {"flow": "device_code"}}
        self.done = threading.Event()

    def get_access_token(self, provider: str) -> str:
        self.calls.append(provider)
        self.done.set()
        return "token"
