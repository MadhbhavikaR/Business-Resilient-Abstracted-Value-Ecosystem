class RunExitApp:
    def __init__(self) -> None:
        self.run_called = False

    def run(self) -> None:
        self.run_called = True
