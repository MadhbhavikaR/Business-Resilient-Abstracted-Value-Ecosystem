class FakeApp:
    def __init__(self, cancel: bool = False) -> None:
        self.calls: list[str] = []
        self._cancel = cancel

    def workflow_started(self, workflow_id: str, workflow_type: str) -> None:
        self.calls.append("started")

    def workflow_step(self, step_id: str) -> None:
        self.calls.append(f"step:{step_id}")

    def workflow_cancel_requested(self) -> bool:
        return self._cancel

    def workflow_finished(self) -> None:
        self.calls.append("finished")
