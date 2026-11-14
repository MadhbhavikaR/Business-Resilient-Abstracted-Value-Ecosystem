class StopSpy:
    def __init__(self) -> None:
        self.stop_calls = 0

    def on_stop(self) -> None:
        self.stop_calls += 1
