from brave.core.session.session_record import SessionRecord


class _EmptyThenDefaultSource:
    """Starts with no sessions. The listener adds the default session on attach."""

    def __init__(self) -> None:
        self._records: list[SessionRecord] = []
        self._current: str | None = None

    def records(self) -> list[SessionRecord]:
        return list(self._records)

    def current_id(self) -> str | None:
        return self._current

    def add_default(self) -> None:
        self._records.append(
            SessionRecord(
                session_id="default-1",
                name="session-default",
                cwd="/work",
                created_at="2026-11-05T10:00:00",
                updated_at="2026-11-05T10:00:00",
            )
        )
        self._current = "default-1"
