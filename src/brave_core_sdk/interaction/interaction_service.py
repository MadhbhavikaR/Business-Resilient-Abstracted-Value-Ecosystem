"""Service that answers ``interaction.request:invoke`` payloads."""

from __future__ import annotations

from collections.abc import Callable

from brave_core_sdk.interaction.interaction_renderer import InteractionRenderer
from brave_core_sdk.interaction.interaction_request import InteractionRequest


class InteractionService:
    """Validates a payload, asks the current renderer, and returns the answer.

    The renderer is chosen per call. This lets a host such as the TUI attach
    after the service starts.

    Args:
        resolve_renderer: Returns the renderer to use for one call.

    """

    def __init__(self, resolve_renderer: Callable[[], InteractionRenderer]) -> None:
        """Store the callable that returns the active renderer."""
        self._resolve_renderer = resolve_renderer

    def invoke(self, payload: dict[str, object]) -> dict[str, object]:
        """Ask one question and return ``{"value": ..., "cancelled": ...}``.

        Raises:
            ValueError: When the payload is invalid. The message names the key and the fix.

        """
        request = InteractionRequest.from_payload(payload)
        renderer = self._resolve_renderer()
        return renderer.render(request).to_payload()
