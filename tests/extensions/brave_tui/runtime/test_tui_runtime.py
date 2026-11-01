"""Runtime-focused TUI tests."""

import logging

from tui_runtime_pkg.tui_runtime import TuiRuntime


class _RegistryWithoutRemove:
    pass


def test_remove_extension_manifest_returns_false_when_registry_has_no_remove(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    runtime._extension_registry = lambda: _RegistryWithoutRemove()  # type: ignore[method-assign]

    assert runtime._remove_extension_manifest("demo") is False


def test_reflective_registry_fallback_is_not_present() -> None:
    assert not hasattr(TuiRuntime, "_remove_extension_from_registry_storage")


def test_console_stream_handlers_detach_and_restore_during_tui_run(tmp_path) -> None:
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    root = logging.getLogger()

    marker_name = "_brave_logging"
    handler = logging.StreamHandler()
    setattr(handler, marker_name, True)
    root.addHandler(handler)
    try:
        detached = runtime._detach_console_stream_handlers()  # noqa: SLF001
        assert handler not in root.handlers
        assert handler in detached

        runtime._restore_console_stream_handlers(detached)  # noqa: SLF001
        assert handler in root.handlers
    finally:
        if handler in root.handlers:
            root.removeHandler(handler)
