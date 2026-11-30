class _NavStateStub:
    def __init__(self) -> None:
        self.can_go_back = True
        self.segments = ("Help", "Current")
        self._back_payload = ("Back title", "Back body")
        self._jump_payload = ("Jump title", "Jump body")

    def back(self) -> tuple[str, str]:
        return self._back_payload

    def jump_to(self, _index: int):
        return self._jump_payload
