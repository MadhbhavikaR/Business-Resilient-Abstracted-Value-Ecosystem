from brave.core.session.session_record import SessionRecord


class _FakeSource:
    def __init__(self, records: list[SessionRecord], current_id: str | None) -> None:
        self._records = list(records)
        self._current = current_id
        self.switched: list[str] = []
        self.renamed: list[tuple[str, str]] = []
        self.deleted: list[str] = []

    def records(self) -> list[SessionRecord]:
        return list(self._records)

    def current_id(self) -> str | None:
        return self._current

    def switch(self, session_id: str) -> str:
        self.switched.append(session_id)
        self._current = session_id
        return f"switched to {session_id}"

    def rename(self, session_id: str, name: str) -> str:
        self.renamed.append((session_id, name))
        return "renamed"

    def delete(self, session_id: str) -> str:
        self.deleted.append(session_id)
        self._records = [r for r in self._records if r.session_id != session_id]
        return "deleted"
