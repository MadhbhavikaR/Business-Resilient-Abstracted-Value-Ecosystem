"""Selection and filter state for the sessions sidebar. Holds no Textual objects."""

from __future__ import annotations

from brave.core.session.session_record import SessionRecord


class SessionSidebarModel:
    """Keeps the active session first, then sessions by last update, newest first."""

    def __init__(self) -> None:
        self._all: list[SessionRecord] = []
        self._records: list[SessionRecord] = []
        self._current_id: str | None = None
        self._query = ""
        self._index = 0

    @property
    def selected_index(self) -> int:
        return self._index

    @property
    def total(self) -> int:
        return len(self._all)

    @property
    def query(self) -> str:
        return self._query

    def load(self, records: list[SessionRecord], current_id: str | None) -> None:
        """Replace the session list. Follow a changed active session, else keep the highlight."""
        active_changed = current_id != self._current_id
        self._current_id = current_id
        newest_first = sorted(records, key=lambda record: record.updated_at, reverse=True)
        # The active session always leads. The rest keep newest-first order.
        self._all = sorted(newest_first, key=lambda record: record.session_id != current_id)
        selected = self.selected()
        keep_id = current_id if active_changed or selected is None else selected.session_id
        self._rebuild(keep_id)

    def set_query(self, query: str) -> None:
        """Filter by name, session id, or folder. A changed query moves the highlight to the top."""
        normalized = query.strip().lower()
        if normalized == self._query:
            return
        self._query = normalized
        self._rebuild(None)

    def _rebuild(self, keep_id: str | None) -> None:
        self._records = [record for record in self._all if self._matches(record)]
        self._index = next(
            (position for position, record in enumerate(self._records) if record.session_id == keep_id),
            0,
        )

    def _matches(self, record: SessionRecord) -> bool:
        if not self._query:
            return True
        fields = (record.name, record.session_id, record.cwd)
        return any(self._query in field.lower() for field in fields)

    def records(self) -> list[SessionRecord]:
        return list(self._records)

    def is_current(self, record: SessionRecord) -> bool:
        return record.session_id == self._current_id

    def selected(self) -> SessionRecord | None:
        if not self._records:
            return None
        return self._records[self._index]

    def select_session(self, session_id: str) -> None:
        self._index = next(
            (position for position, record in enumerate(self._records) if record.session_id == session_id),
            self._index,
        )

    def move(self, step: int) -> None:
        if not self._records:
            return
        self._index = max(0, min(len(self._records) - 1, self._index + step))
