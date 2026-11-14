"""Formats session records as an aligned text table."""

from __future__ import annotations

from collections.abc import Sequence

from brave.core.session.session_record import SessionRecord

_HEADERS = ("ACTIVE", "ID", "NAME", "CWD", "UPDATED")


class SessionTableFormatter:
    """Render session records as a fixed-width table."""

    def format(self, records: Sequence[SessionRecord], active_id: str | None) -> str:
        if not records:
            return "no sessions. fix: run 'brave session new <name>' to create one"
        rows = [
            [
                "*" if record.session_id == active_id else "",
                record.session_id,
                record.name,
                record.cwd,
                record.updated_at,
            ]
            for record in records
        ]
        widths = [
            max(len(header), *(len(row[index]) for row in rows)) for index, header in enumerate(_HEADERS)
        ]
        lines = [self._line(_HEADERS, widths)]
        lines.extend(self._line(row, widths) for row in rows)
        return "\n".join(lines)

    @staticmethod
    def _line(cells: Sequence[str], widths: Sequence[int]) -> str:
        return "  ".join(cell.ljust(width) for cell, width in zip(cells, widths, strict=True)).rstrip()
