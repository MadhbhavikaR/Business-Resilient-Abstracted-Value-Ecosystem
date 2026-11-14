"""Date and time picker widgets for BSML control tags."""

from __future__ import annotations

from textual.widgets import Input, Select

from brave_tui_sdk.app.calendar_picker_options import CalendarPickerOptions


class PickerWidgets:
    """Namespace for picker widget implementations."""

    class DatePickerInput(Input):
        """Input-backed date picker with an ISO date placeholder."""

        def __init__(self, *, value: str = "", placeholder: str = "", **kwargs: object) -> None:
            """Create the date input.

            Args:
                value: The initial date text.
                placeholder: The placeholder text. Defaults to ``YYYY-MM-DD``.
                **kwargs: Extra keyword arguments passed to ``Input``.

            """
            super().__init__(
                value=value,
                placeholder=placeholder or "YYYY-MM-DD",
                **kwargs,
            )

    class TimePickerInput(Input):
        """Input-backed time picker with a local-time placeholder."""

        def __init__(self, *, value: str = "", placeholder: str = "", **kwargs: object) -> None:
            """Create the time input.

            Args:
                value: The initial time text.
                placeholder: The placeholder text. Defaults to ``HH:MM``.
                **kwargs: Extra keyword arguments passed to ``Input``.

            """
            super().__init__(
                value=value,
                placeholder=placeholder or "HH:MM",
                **kwargs,
            )

    class CalendarPickerSelect(Select):
        """Select-backed calendar picker that renders one month of date options."""

        def __init__(
            self,
            *,
            month: str | None = None,
            value: str | object = Select.NULL,
            allow_blank: bool = False,
            prompt: str = "Select date",
            **kwargs: object,
        ) -> None:
            """Create the calendar select for one month.

            Args:
                month: The month to show, normalized by ``CalendarPickerOptions``.
                    If ``None``, the normalizer chooses the default month.
                value: The initially selected date, or ``Select.NULL``.
                allow_blank: Whether the select allows an empty value.
                prompt: The text shown when no date is selected.
                **kwargs: Extra keyword arguments passed to ``Select``.

            """
            target_month = CalendarPickerOptions.normalize_month(month)
            options = CalendarPickerOptions.month_options(target_month)
            super().__init__(
                options=options,
                value=value,
                allow_blank=allow_blank,
                prompt=prompt,
                **kwargs,
            )


DatePickerInput = PickerWidgets.DatePickerInput
TimePickerInput = PickerWidgets.TimePickerInput
CalendarPickerSelect = PickerWidgets.CalendarPickerSelect

_normalize_month = CalendarPickerOptions.normalize_month
_month_options = CalendarPickerOptions.month_options

__all__ = [
    "CalendarPickerOptions",
    "CalendarPickerSelect",
    "DatePickerInput",
    "PickerWidgets",
    "TimePickerInput",
    "_month_options",
    "_normalize_month",
]
