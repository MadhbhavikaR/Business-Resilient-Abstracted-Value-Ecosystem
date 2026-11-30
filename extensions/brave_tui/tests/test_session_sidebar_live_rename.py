"""Live-path regression: rename from the sidebar with real key presses on the real runtime."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from textual.widgets import Input

from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.engine.services import ServiceRegistry
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_sidebar_widget import (
    SessionSidebarWidget,
)
from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime


@pytest.fixture
def brave_home(tmp_path, monkeypatch) -> Path:
    home = tmp_path / "brave-home"
    monkeypatch.setenv("BRAVE_HOME", str(home))
    return home


def test_sidebar_rename_with_typed_keys_persists_on_real_runtime(brave_home, tmp_path) -> None:
    asyncio.run(_rename_with_typed_keys(tmp_path))


async def _rename_with_typed_keys(tmp_path: Path) -> None:
    store = SessionSecretStore(tmp_path / "secrets.enc", master_key=b"test-key", allow_managed_key=False)
    services = ServiceRegistry()
    services.add("secrets.store", store)
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui"), "interactive": True})
    runtime.bind_services(services)
    app = runtime.create_app()

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        controller = runtime.session_controller()
        assert controller is not None
        controller.start_new("rename-me")
        sidebar = app.query_one(SessionSidebarWidget)
        sidebar.refresh_if_shown()
        app.query_one("#command-input", Input).focus()
        await pilot.pause()

        await pilot.press("f2")
        await pilot.pause()
        search = app.query_one("#session-sidebar-search", Input)
        assert search.value == "rename-me"

        search.action_end()
        for _ in range(len("rename-me")):
            await pilot.press("backspace")
        await pilot.press(*"renamed")
        await pilot.press("enter")
        await pilot.pause()

        assert controller.service.current().name == "renamed"
        assert sidebar._model.records()[0].name == "renamed"
