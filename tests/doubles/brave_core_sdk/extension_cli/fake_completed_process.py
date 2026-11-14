class FakeCompletedProcess:
    def __init__(self, returncode: int) -> None:
        self.returncode = returncode
