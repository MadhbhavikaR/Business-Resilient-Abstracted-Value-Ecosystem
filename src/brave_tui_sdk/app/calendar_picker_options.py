"""Calendar month/date option helpers for picker controls."""

from __future__ import annotations

from calendar import monthrange
from datetime import date


class CalendarPickerOptions:
    """Builds calendar month/date options for picker controls."""

    @staticmethod
    def normalize_month(month_value: str | None) -> date:
        """Return the first date of the requested month or current month."""
        if not month_value:
            today = date.today()
            return date(today.year, today.month, 1)
        parsed = date.fromisoformat(f"{month_value.strip()}-01")
        return date(parsed.year, parsed.month, 1)

    @staticmethod
    def month_options(target_month: date) -> list[tuple[str, str]]:
        """Build one ``(label, value)`` option entry per day in a month."""
        _first_weekday, day_count = monthrange(target_month.year, target_month.month)
        options: list[tuple[str, str]] = []
        for day in range(1, day_count + 1):
            current = date(target_month.year, target_month.month, day)
            options.append((current.strftime("%a %d %b %Y"), current.isoformat()))
        return options


_normalize_month = CalendarPickerOptions.normalize_month
_month_options = CalendarPickerOptions.month_options
