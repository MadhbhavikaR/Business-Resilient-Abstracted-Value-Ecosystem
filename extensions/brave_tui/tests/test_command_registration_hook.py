"""Tests for minimal external command registration SDK hook."""

from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime


def test_sdk_register_adds_commands_to_runtime_registry():
    runtime = TuiRuntime({"interactive": False})
    sdk = runtime.command_sdk()
    sdk.register(
        "/custom",
        description="custom command",
        handler=lambda _app, _args: "ok",
        allow_when_locked=True,
    )

    assert "/custom" in runtime.commands.complete("/cu")
    assert runtime.commands.execute("/custom", object(), [], locked_mode=True) == "ok"


def test_sdk_register_coexists_with_builtin_registrar_commands():
    runtime = TuiRuntime({"interactive": False})
    sdk = runtime.command_sdk()
    sdk.register(
        "/custom-two",
        description="custom command 2",
        handler=lambda _app, _args: "ok2",
        allow_when_locked=True,
    )

    assert "/extension:install" in runtime.commands.all()
    assert runtime.commands.execute("/custom-two", object(), [], locked_mode=True) == "ok2"
