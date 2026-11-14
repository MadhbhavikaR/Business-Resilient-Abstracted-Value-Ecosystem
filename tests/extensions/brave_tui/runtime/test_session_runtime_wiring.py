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
