"""Tests for the workflows ``interaction.request`` provider and its renderer choice."""

from __future__ import annotations

from pathlib import Path

from brave_core_sdk.interaction.stdin_interaction_renderer import StdinInteractionRenderer
from brave_workflows.brave_workflows_extension import WorkflowsExtension
from brave_workflows.services.brave_workflows_peer_interaction_renderer_resolver import (
    TUI_RENDERER_SERVICE,
    PeerInteractionRendererResolver,
)
from fakes.fake_context import FakeContext
from fakes.tui_renderer import TuiRenderer


def test_resolver_prefers_tui_renderer_when_registered() -> None:
    services = {TUI_RENDERER_SERVICE: TuiRenderer()}
    resolver = PeerInteractionRendererResolver(lambda: services)

    assert resolver() is services[TUI_RENDERER_SERVICE]


def test_resolver_falls_back_to_stdin_without_tui() -> None:
    resolver = PeerInteractionRendererResolver(lambda: {})

    assert isinstance(resolver(), StdinInteractionRenderer)


def test_resolver_sees_renderer_attached_after_start() -> None:
    services: dict[str, object] = {}
    resolver = PeerInteractionRendererResolver(lambda: services)
    first = resolver()

    services[TUI_RENDERER_SERVICE] = TuiRenderer()

    assert isinstance(first, StdinInteractionRenderer)
    assert resolver() is services[TUI_RENDERER_SERVICE]


def test_extension_exports_interaction_request_service() -> None:
    extension = WorkflowsExtension()
    extension.on_initialize({"extensions": {"brave-workflows": {}}})

    services = extension.provide_services(
        FakeContext({TUI_RENDERER_SERVICE: TuiRenderer()}, root=Path(__file__).resolve().parents[2])
    )

    assert "interaction.request" in services
    result = services["interaction.request"].invoke({"kind": "text", "prompt": "Name?"})
    assert result == {"value": "from-tui", "cancelled": False}
