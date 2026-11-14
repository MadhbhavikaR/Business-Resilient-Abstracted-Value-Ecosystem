from __future__ import annotations


class Provider:
    def __init__(
        self,
        key: str,
        state: dict[str, object] | None = None,
        cwd: str | None = None,
        restore_ok: bool = True,
    ) -> None:
        self.key = key
        self._state = state
        self._cwd = cwd
        self._restore_ok = restore_ok
        self.restored: list[dict[str, object]] = []

    def capture(self) -> dict[str, object] | None:
        return self._state

    def working_directory(self) -> str | None:
        return self._cwd

    def restore(self, state: dict[str, object], fallback_cwd: str | None) -> bool:
        self.restored.append(state)
        return self._restore_ok
