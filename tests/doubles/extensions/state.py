from __future__ import annotations


class State:
    def __init__(self) -> None:
        self._data: dict[tuple[str, str], object] = {}

    def set(self, extension_id: str, key: str, value: object) -> None:
        self._data[(extension_id, key)] = value

    def get(self, extension_id: str, key: str, default: object | None = None) -> object | None:
        return self._data.get((extension_id, key), default)
