"""Tests for TUI runtime service module."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from types import ModuleType


class _StubTuiRuntime:
    created: list["_StubTuiRuntime"] = []

    def __init__(self, config: dict[str, object]) -> None:
        self.config = config
        self.bound_services: list[object] = []
        self.general_configs: list[object] = []
        _StubTuiRuntime.created.append(self)

    def bind_services(self, services: object) -> None:
        self.bound_services.append(services)

    def set_general_config(self, config_section: object) -> None:
        self.general_configs.append(config_section)


def _load_tui_runtime_service_module():
    module_name = "tui_runtime_pkg.tui_runtime"
    previous = sys.modules.get(module_name)

    tui_runtime_module = ModuleType(module_name)
    tui_runtime_module.TuiRuntime = _StubTuiRuntime
    sys.modules[module_name] = tui_runtime_module

    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "brave_tui"
        / "src"
        / "services"
        / "tui_runtime_service.py"
    )
    spec = importlib.util.spec_from_file_location("_tui_runtime_service_test", module_path)
    if spec is None or spec.loader is None:
        raise AssertionError("Failed to load tui_runtime_service module spec")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    finally:
        if previous is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous
    return module


_TUI_RUNTIME_SERVICE_MODULE = _load_tui_runtime_service_module()
TuiRuntimeService = _TUI_RUNTIME_SERVICE_MODULE.TuiRuntimeService


class _StubConfig:
    def section(self, name: str) -> dict[str, str]:
        return {"section": name}


class _StubContext:
    def __init__(self, config: object | None) -> None:
        self.config = config


class TestTuiRuntimeService:
    """Verify runtime service lifecycle behavior."""

    def test_runtime_lazy_initialization_and_memoization(self) -> None:
        _StubTuiRuntime.created.clear()
        config = {"interactive_non_tty": False}
        service = TuiRuntimeService(config)

        first = service.runtime()
        second = service.runtime()

        assert first is second
        assert len(_StubTuiRuntime.created) == 1
        assert _StubTuiRuntime.created[0].config == config

    def test_bind_services_only_delegates_for_non_none_services(self) -> None:
        _StubTuiRuntime.created.clear()
        service = TuiRuntimeService({})

        service.bind_services(None)
        runtime = service.runtime()
        assert runtime.bound_services == []

        payload = object()
        service.bind_services(payload)

        assert runtime.bound_services == [payload]

    def test_apply_general_config_delegates_when_context_has_config(self) -> None:
        _StubTuiRuntime.created.clear()
        service = TuiRuntimeService({})
        runtime = service.runtime()

        service.apply_general_config(_StubContext(None))
        assert runtime.general_configs == []

        service.apply_general_config(_StubContext(_StubConfig()))

        assert runtime.general_configs == [{"section": "general"}]
