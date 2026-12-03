"""Tests for provider-backed canvas drill-down and navigation restoration."""

from __future__ import annotations

import asyncio

from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession
from brave_tui.tui_canvas.brave_tui_canvas_viewer_app import CanvasViewerApp
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_detail import DiagramCanvasDetail

ROOT = "flowchart LR\nserver[Server] --> deployments[Deployments]\n"
DEPLOYMENTS = "flowchart TD\nproduction[Production] --> configuration[Configuration]\n"


class _Provider:
    def resolve(self, context_id: str, item_id: str, label: str) -> DiagramCanvasDetail | None:
        if context_id == "root" and item_id == "server":
            return DiagramCanvasDetail("deployments", "Deployments", source=DEPLOYMENTS)
        if context_id == "deployments" and item_id == "configuration":
            return DiagramCanvasDetail(
                "configuration",
                "Deployment configuration",
                fields=(("replicas", "3"), ("region", "primary"), ("token", "must-not-display")),
            )
        return None



def test_enter_and_escape_use_the_provider_activation_and_back_paths() -> None:
    async def scenario() -> tuple[str, str | None]:
        service = CanvasService()
        options = CanvasRenderOptions()
        session = CanvasViewerSession(
            service,
            service.parse(ROOT, options),
            options,
            detail_provider=_Provider(),
        )
        async with CanvasViewerApp(session, animate=False).run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()
            child_context = session.context_id
            await pilot.press("escape")
            await pilot.pause()
        return child_context, session.selected

    assert asyncio.run(scenario()) == ("deployments", "server")



def test_drilldown_uses_stable_ids_and_restores_parent_selection_and_viewport() -> None:
    service = CanvasService()
    options = CanvasRenderOptions()
    session = CanvasViewerSession(
        service,
        service.parse(ROOT, options),
        options,
        detail_provider=_Provider(),
    )
    session.select("server")
    assert session.activate((7, 4))
    assert session.breadcrumbs == ("Diagram", "Deployments")
    assert session.selected == "production"
    session.select("configuration")
    assert session.activate((2, 1))
    assert "replicas: 3" in session.inspect()
    assert "token: [redacted]" in session.inspect()
    assert "must-not-display" not in session.inspect()
    assert session.breadcrumbs[-1] == "Deployment configuration"
    assert session.back()
    assert session.context_id == "deployments"
    assert session.restored_viewport == (2, 1)
    assert session.back()
    assert session.selected == "server"
    assert session.restored_viewport == (7, 4)
    assert not session.can_go_back
