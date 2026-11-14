"""Port that a host implements to show an interaction to the user."""

from __future__ import annotations

from typing import Protocol

from brave_core_sdk.interaction.interaction_request import InteractionRequest
from brave_core_sdk.interaction.interaction_response import InteractionResponse


class InteractionRenderer(Protocol):
    """Shows one request and returns the user answer.

    A renderer blocks until the user answers or cancels.
    """

    def render(self, request: InteractionRequest) -> InteractionResponse:
        """Show the request and return the answer."""
        ...
