"""Stateful resume/discard selection model for command-driven UX."""

from __future__ import annotations

from tui_state.persisted_workflow import PersistedWorkflow


class ResumeScreen:
    """Maintains resumable workflow selection and key-driven actions."""

    def __init__(self, records: list[PersistedWorkflow]) -> None:
        self._records = list(records)
        self._open = False
        self._index = 0

    def open(self) -> None:
        self._open = True

    def close(self) -> None:
        self._open = False

    @property
    def is_open(self) -> bool:
        return self._open

    @property
    def selected_index(self) -> int:
        return self._index

    def selected(self) -> PersistedWorkflow | None:
        if not self._records:
            return None
        self._index = max(0, min(self._index, len(self._records) - 1))
        return self._records[self._index]

    def records(self) -> list[PersistedWorkflow]:
        return list(self._records)

    def handle_key(self, key: str) -> tuple[str, str | None]:
        if not self._open:
            return ("noop", None)
        action = "noop"
        workflow_id: str | None = None
        if key == "up" and self._records:
            self._index = max(0, self._index - 1)
            action = "move"
        elif key == "down" and self._records:
            self._index = min(len(self._records) - 1, self._index + 1)
            action = "move"
        elif key in {"enter", "return"}:
            selected = self.selected()
            action = "resume"
            workflow_id = selected.workflow_id if selected else None
        elif key.lower() == "d":
            selected = self.selected()
            action = "discard"
            workflow_id = selected.workflow_id if selected else None
        elif key in {"escape", "esc"}:
            self.close()
            action = "close"
        return (action, workflow_id)
