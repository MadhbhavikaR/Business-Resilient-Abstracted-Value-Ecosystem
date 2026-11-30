from pathlib import Path


class FakeShell:
    """Stands in for the terminal provider. Records restore calls for assertions."""

    key = "fake.shell"

    def __init__(self, cwd: str) -> None:
        self.cwd = cwd
        self.env: dict[str, str] | None = None
        self.restore_calls: list[dict[str, object]] = []

    def capture(self) -> dict[str, object]:
        return {"cwd": self.cwd, "env": self.env}

    def working_directory(self) -> str:
        return self.cwd

    def restore(self, state: dict[str, object], fallback_cwd: str | None) -> bool:
        self.restore_calls.append(state)
        cwd = str(state.get("cwd") or fallback_cwd)
        if not Path(cwd).is_dir():
            return False
        self.cwd = cwd
        self.env = state.get("env")  # type: ignore[assignment]
        return True
