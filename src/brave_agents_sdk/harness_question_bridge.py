"""Show harness questions and permissions through the core interaction renderer."""

from __future__ import annotations

import threading
from collections.abc import Mapping
from typing import Any

from brave_core_sdk.interaction.interaction_request import APPROVE_DENY_CHOICES

RENDERER_SERVICE = "interaction.renderer.tui"
PERMISSION_KIND = "permission"
APPROVE = "approve"
DENY = "deny"
CANCELLED_ANSWER = "The user cancelled the question. Continue without an answer."
DEFAULT_POPUP_WAIT_SECONDS = 120.0
_RENDER_LOCK = threading.Lock()


def render_form(
    services: Mapping[str, Any],
    harness_name: str,
    title: str,
    message: str,
    fields: list[dict[str, object]],
    timeout_seconds: float | None = None,
) -> dict[str, object] | None:
    """Show several fields in one TUI popup and return their values by name.

    The renderer is read from ``services`` at each call, because the TUI may
    load after the harness. Returns None when the user cancels. Blocks, so run
    it on a worker thread. One popup is open at a time. ``timeout_seconds``
    sets the answer wait and the popup countdown. None keeps the renderer default.

    Raises:
        RuntimeError: When the host has no TUI renderer, or no answer arrives in time.
    """
    renderer = services.get(RENDERER_SERVICE)
    if renderer is None:
        raise RuntimeError(
            f"{harness_name}: no TUI interaction renderer is registered. "
            "fix: start the BRAVE TUI, then run the command again."
        )
    with _RENDER_LOCK:
        return renderer.render_form(title, message, fields, timeout_seconds=timeout_seconds)


def _choice_options(choices: list[str]) -> list[dict[str, str]]:
    return [{"label": choice, "value": choice} for choice in choices]


def _combine_answer(choice: str, note: str) -> str:
    """Join the picked option and the optional note into one answer text."""
    return "\n".join(part for part in (choice, note) if part)


class HarnessQuestionBridge:
    """Answer a harness question or permission with a TUI popup.

    Attributes:
        services: Host service registry that holds the TUI renderer.
    """

    def __init__(
        self,
        services: Mapping[str, Any],
        harness_name: str,
        popup_wait_seconds: float = DEFAULT_POPUP_WAIT_SECONDS,
    ) -> None:
        """Bind the bridge to the host services.

        Args:
            services: Host service registry. Read at each call.
            harness_name: Harness identifier, used in the prompt text.
            popup_wait_seconds: Seconds that each popup waits for an answer.
        """
        self._services = services
        self._harness_name = harness_name
        self._popup_wait_seconds = popup_wait_seconds

    def ask(self, event: Mapping[str, Any]) -> str:
        """Show the event and return the answer text.

        Permission events return ``approve`` or ``deny``. When the event lists
        choices, the permission popup offers them and returns the picked one.
        A cancel or any other answer denies the permission. Question events show
        the choices as clickable options, plus an optional note field. A cancel
        or an empty answer returns ``CANCELLED_ANSWER``.

        Raises:
            RuntimeError: When the host has no TUI renderer.
        """
        text = str(event.get("text", ""))
        choices = [str(choice) for choice in event.get("choices") or []]
        if event.get("kind") == PERMISSION_KIND:
            return self._ask_permission(text, choices)
        return self._ask_question(text, choices)

    def _ask_permission(self, text: str, choices: list[str]) -> str:
        options = choices or list(APPROVE_DENY_CHOICES)
        fields: list[dict[str, object]] = [
            {
                "name": "decision",
                "kind": "radio",
                "label": "Decision",
                "options": _choice_options(options),
                "value": DENY,
            }
        ]
        values = render_form(
            self._services,
            self._harness_name,
            f"{self._harness_name}: permission request",
            f"{self._harness_name} wants to run this action. Allow it?\n\n{text}",
            fields,
            self._popup_wait_seconds,
        )
        if values is None:
            return DENY
        decision = str(values.get("decision"))
        return decision if decision in options else DENY

    def _ask_question(self, text: str, choices: list[str]) -> str:
        fields: list[dict[str, object]] = []
        if choices:
            fields.append(
                {"name": "choice", "kind": "radio", "label": "Options", "options": _choice_options(choices)}
            )
        fields.append({"name": "note", "kind": "text", "label": "Additional input (optional)"})
        values = render_form(
            self._services,
            self._harness_name,
            f"{self._harness_name}: question",
            text,
            fields,
            self._popup_wait_seconds,
        )
        if values is None:
            return CANCELLED_ANSWER
        answer = _combine_answer(str(values.get("choice") or ""), str(values.get("note") or "").strip())
        return answer or CANCELLED_ANSWER
