"""Chooses the interaction renderer for one ``interaction.request`` call."""

from __future__ import annotations

from collections.abc import Callable

from brave_core_sdk.interaction.interaction_renderer import InteractionRenderer
from brave_core_sdk.interaction.stdin_interaction_renderer import StdinInteractionRenderer

TUI_RENDERER_SERVICE = "interaction.renderer.tui"


class PeerInteractionRendererResolver:
    """Prefers a TUI renderer provided by a peer, and falls back to stdin.

    The workflows extension does not import ``brave_tui``. It looks up the
    renderer by service name at call time.

    Args:
        peer_services: Returns the live service mapping of the engine.
        fallback: Renderer used when no TUI renderer is registered.
    """

    def __init__(
        self,
        peer_services: Callable[[], dict[str, object]],
        fallback: InteractionRenderer | None = None,
    ) -> None:
        self._peer_services = peer_services
        self._fallback: InteractionRenderer = fallback or StdinInteractionRenderer()

    def __call__(self) -> InteractionRenderer:
        services = self._peer_services()
        candidate = services.get(TUI_RENDERER_SERVICE)
        if candidate is not None and hasattr(candidate, "render"):
            return candidate
        return self._fallback
