from __future__ import annotations


class FakeInputs:
    """Minimal input service for flag-building rules."""

    def __init__(self, properties: dict) -> None:
        self._properties = properties

    def ids(self) -> tuple[str, ...]:
        return ("demo",)

    def schema(self, _workflow_id: str) -> dict:
        return {"properties": self._properties}

    def resolve(self, _workflow_id, supplied=None, stdin_text=None, prompter=None) -> dict:
        return dict(supplied or {})
