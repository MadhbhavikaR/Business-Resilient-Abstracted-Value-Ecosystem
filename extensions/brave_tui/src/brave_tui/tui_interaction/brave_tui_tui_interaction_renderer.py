"""Renders ``interaction.request`` as a TUI form popup and waits for the answer."""

from __future__ import annotations

import threading

from brave_core_sdk.interaction.interaction_answer_parser import InteractionAnswerParser
from brave_core_sdk.interaction.interaction_kind import InteractionKind
from brave_core_sdk.interaction.interaction_request import InteractionRequest
from brave_core_sdk.interaction.interaction_response import InteractionResponse, InteractionValue

FIELD_NAME = "answer"

_FIELD_KIND_BY_INTERACTION: dict[InteractionKind, str] = {
    InteractionKind.TEXT: "text",
    InteractionKind.FILE: "text",
    InteractionKind.SECRET: "password",
    InteractionKind.CONFIRM: "checkbox",
    InteractionKind.SINGLE_CHOICE: "dropdown",
    InteractionKind.APPROVE_DENY: "dropdown",
    InteractionKind.MULTI_CHOICE: "text",
}


class TuiInteractionRenderer:
    """Shows each request in a popup and blocks until the user answers.

    Call ``render`` off the TUI event loop thread. A call on that thread
    would wait for a popup that cannot open, so the wait ends with a timeout.

    Args:
        runtime: The TUI SDK runtime. Must offer ``open_input_form_popup``.
        timeout_seconds: Longest wait for one answer.
    """

    def __init__(self, runtime: object, timeout_seconds: float = 3600.0) -> None:
        self._runtime = runtime
        self._timeout_seconds = timeout_seconds
        self._parser = InteractionAnswerParser()

    def render(self, request: InteractionRequest) -> InteractionResponse:
        """Open the popup, wait for the submit or cancel, and return the answer.

        Raises:
            RuntimeError: When no answer arrives before the timeout.
        """
        values = self._open_and_wait(self._schema(request))
        if values is None:
            return InteractionResponse(value=None, cancelled=True)
        return InteractionResponse(value=self._answer(request, values.get(FIELD_NAME)))

    def render_form(
        self,
        title: str,
        message: str,
        fields: list[dict[str, object]],
        submit_label: str = "Submit",
        timeout_seconds: float | None = None,
    ) -> dict[str, object] | None:
        """Show several named fields in one popup and return their values by name.

        Each field uses the TUI form kinds: ``text``, ``password``, ``checkbox``,
        or ``dropdown`` (with ``options``). Returns None when the user cancels.
        ``timeout_seconds`` sets the answer wait. The popup shows a countdown
        when it is set. None keeps the renderer default.

        Raises:
            RuntimeError: When no answer arrives before the timeout.
        """
        schema: dict[str, object] = {
            "title": title,
            "message": message,
            "fields": fields,
            "submit_label": submit_label,
            "cancel_label": "Cancel",
        }
        if timeout_seconds is not None:
            schema["timeout_seconds"] = timeout_seconds
        return self._open_and_wait(schema, timeout_seconds)

    def _open_and_wait(
        self, schema: dict[str, object], timeout_seconds: float | None = None
    ) -> dict[str, object] | None:
        wait_seconds = self._timeout_seconds if timeout_seconds is None else float(timeout_seconds)
        done = threading.Event()
        outcome: dict[str, object] = {}

        def on_done(values: dict[str, object] | None) -> None:
            outcome["values"] = values
            done.set()

        self._runtime.open_input_form_popup(schema=schema, on_done=on_done)
        if not done.wait(wait_seconds):
            self._runtime.close_input_form_popup()
            raise RuntimeError(
                f"interaction timed out after {wait_seconds:g} seconds. "
                "fix: answer the popup in time, or call interaction.request from a worker thread"
            )
        values = outcome.get("values")
        return values if isinstance(values, dict) else None

    def _answer(self, request: InteractionRequest, raw: object) -> InteractionValue:
        if request.kind is InteractionKind.CONFIRM and isinstance(raw, bool):
            return raw
        text = "" if raw is None else str(raw)
        return self._parser.parse(request, text)

    def _schema(self, request: InteractionRequest) -> dict[str, object]:
        field: dict[str, object] = {
            "name": FIELD_NAME,
            "kind": _FIELD_KIND_BY_INTERACTION[request.kind],
            "label": request.prompt,
            "required": request.required,
        }
        if request.choices:
            field["options"] = list(request.choices)
        if request.default is not None:
            field["value"] = request.default
        return {
            "title": "Input required",
            "message": request.prompt,
            "fields": [field],
            "submit_label": "Submit",
            "cancel_label": "Cancel",
        }
