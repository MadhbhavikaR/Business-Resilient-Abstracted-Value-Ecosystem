"""Tests for TUI runtime core bridge adapter."""

from __future__ import annotations

import pytest

from brave_tui.tui_runtime_pkg.brave_tui_core_bridge import RuntimeCoreBridge


class TestRuntimeCoreBridge:
    """Verify bridge delegation to bootstrap composition root."""

    def test_build_extension_registry_delegates(self, monkeypatch: pytest.MonkeyPatch) -> None:
        sentinel = object()

        def _fake_builder(sources: list[str], known=None):
            assert sources == ["extensions/brave_tui"]
            assert known is None
            return sentinel

        monkeypatch.setattr(
            "brave_tui.tui_runtime_pkg.brave_tui_core_bridge.BootstrapCompositionRoot.build_extension_registry",
            _fake_builder,
        )

        bridge = RuntimeCoreBridge()

        assert bridge.build_extension_registry(["extensions/brave_tui"]) is sentinel

    def test_create_bus_delegates(self, monkeypatch: pytest.MonkeyPatch) -> None:
        sentinel = object()

        def _fake_create_bus():
            return sentinel

        monkeypatch.setattr(
            "brave_tui.tui_runtime_pkg.brave_tui_core_bridge.BootstrapCompositionRoot.create_bus",
            _fake_create_bus,
        )

        bridge = RuntimeCoreBridge()

        assert bridge.create_bus() is sentinel
