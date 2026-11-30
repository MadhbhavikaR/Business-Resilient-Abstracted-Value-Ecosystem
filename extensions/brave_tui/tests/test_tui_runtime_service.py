"""Tests for TUI runtime service module."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from types import ModuleType

from doubles.extensions.brave_tui.stub_config import _StubConfig
from doubles.extensions.brave_tui.stub_context import _StubContext
from doubles.extensions.brave_tui.stub_tui_runtime import _StubTuiRuntime


def _load_tui_runtime_service_module():
    module_name = "brave_tui.tui_runtime_pkg.brave_tui_tui_runtime"
    previous = sys.modules.get(module_name)

    tui_runtime_module = ModuleType(module_name)
    tui_runtime_module.TuiRuntime = _StubTuiRuntime
    sys.modules[module_name] = tui_runtime_module

    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "brave_tui"
        / "src"
        / "brave_tui"
        / "services"
        / "brave_tui_tui_runtime_service.py"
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
        assert _StubTuiRuntime.created[0].constructor_extension_root is None

    def test_bind_services_only_delegates_for_non_none_services(self) -> None:
        _StubTuiRuntime.created.clear()
        service = TuiRuntimeService({})

        service.bind_services(None)
        runtime = service.runtime()
        assert runtime.bound_services == []

        payload = object()
        service.bind_services(payload)

        assert runtime.bound_services == [payload]

    def test_runtime_receives_extension_root_before_initialization(self) -> None:
        _StubTuiRuntime.created.clear()
        service = TuiRuntimeService({})
        extension_root = Path("/tmp/brave-tui-extension")

        runtime = service.runtime(_StubContext(None, root=extension_root))

        assert runtime.constructor_extension_root == extension_root

    def test_apply_general_config_delegates_when_context_has_config(self) -> None:
        _StubTuiRuntime.created.clear()
        service = TuiRuntimeService({})
        runtime = service.runtime()

        service.apply_general_config(_StubContext(None))
        assert runtime.general_configs == []

        service.apply_general_config(_StubContext(_StubConfig()))

        assert runtime.general_configs == [{"section": "general"}]
