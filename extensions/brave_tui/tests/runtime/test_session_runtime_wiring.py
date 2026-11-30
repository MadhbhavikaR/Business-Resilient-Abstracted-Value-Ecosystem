"""Tests for capability registration rules and the session controller wiring in TuiRuntime."""

from __future__ import annotations

import pytest

from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime


def _runtime(tmp_path) -> TuiRuntime:
    return TuiRuntime({"home_root": str(tmp_path / "tui")})


def test_same_owner_can_reregister_capability(tmp_path) -> None:
    runtime = _runtime(tmp_path)
    runtime.register_capability("terminal", "demo.echo", lambda p: {"v": 1})
    runtime.register_capability("terminal", "demo.echo", lambda p: {"v": 2})

    assert runtime.invoke_capability("demo.echo", {}) == {"v": 2}


def test_other_owner_cannot_take_over_capability(tmp_path) -> None:
    runtime = _runtime(tmp_path)
    runtime.register_capability("terminal", "demo.echo", lambda p: {})

    with pytest.raises(ValueError, match="already registered by terminal"):
        runtime.register_capability("intruder", "demo.echo", lambda p: {})


def test_session_controller_is_none_without_secrets_store(tmp_path) -> None:
    runtime = _runtime(tmp_path)

    assert runtime.session_controller() is None


def test_repeated_master_key_lock_keeps_one_login_page(tmp_path) -> None:
    import asyncio

    from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
    from brave_tui.tui_events.brave_tui_event_bus import EventBus

    class _Store:
        unlocked = False

        def lock(self) -> None:
            self.unlocked = False

        def needs_master_key_setup(self) -> bool:
            return False

    async def _scenario() -> None:
        runtime = _runtime(tmp_path)
        runtime._services = {"secrets.store": _Store()}
        app = TuiApp(CommandRegistry(), EventBus())
        async with app.run_test() as pilot:
            await pilot.pause()
            runtime._active_app = app
            runtime._lock_master_session("master-key session locked")
            await pilot.pause()
            # Opening a panel dismisses the login page, but its node can still be in the tree.
            app._dismiss_workspace_modals()
            runtime._lock_master_session("master-key session locked")
            await pilot.pause()
            login_pages = [screen for screen in app.screen_stack if getattr(screen, "id", "") == "login-page"]
            assert len(login_pages) <= 1

    asyncio.run(_scenario())
