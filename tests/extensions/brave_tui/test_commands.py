"""Tests for command registry behaviors."""

import pytest

from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry


def test_register_rejects_collisions():
    registry = CommandRegistry()
    registry.register("/status", description="status")
    with pytest.raises(ValueError):
        registry.register("status")


def test_complete_applies_locked_mode_filtering_and_sorted_matches():
    registry = CommandRegistry()
    registry.register("/status", allow_when_locked=True)
    registry.register("/quit", allow_when_locked=True)
    registry.register("/custom")

    unlocked = registry.complete("/cu", locked_mode=False)
    locked = registry.complete("/", locked_mode=True)

    assert unlocked == ["/custom"]
    assert "/custom" not in locked
    assert locked == ["/quit", "/status"]


def test_execute_validates_unknown_and_locked_commands():
    registry = CommandRegistry()
    registry.register("/cancel", allow_when_locked=True)
    registry.register("/custom", allow_when_locked=False)

    with pytest.raises(KeyError):
        registry.execute("/missing", object())

    with pytest.raises(PermissionError):
        registry.execute("/custom", object(), locked_mode=True)


def test_execute_passes_args_to_handler_and_returns_message():
    registry = CommandRegistry()

    def handler(_app, args):
        return f"echo:{'|'.join(args)}"

    registry.register("/echo", handler=handler)
    assert registry.execute("/echo", object(), args=["a", "b"]) == "echo:a|b"


def test_suggestions_include_inline_descriptions_and_help_aliases():
    registry = CommandRegistry()
    registry.register(
        "/cancel",
        description="Cancels the active workflow",
        allow_when_locked=True,
        man_page="NAME\n    /cancel - cancel workflow",
    )
    registry.register("/custom", description="Custom", allow_when_locked=False)

    lines = registry.describe_suggestions("/ca", locked_mode=False, limit=5)

    assert any(line.startswith("/cancel : Cancels the active workflow") for line in lines)
    assert any(line.startswith("/cancel:? : Detailed command help") for line in lines)


def test_suggestions_for_slash_query_are_sorted_and_include_question_help():
    registry = CommandRegistry()
    registry.register("/status", description="Show runtime status")
    registry.register("/cancel", description="Cancels the active workflow")

    lines = registry.describe_suggestions("/", locked_mode=False, limit=5)

    assert lines[0].startswith("? : Help")
    assert lines[1].startswith("/cancel :")
    assert lines[2].startswith("/status :")


def test_unregister_and_unregister_many_remove_registered_commands():
    registry = CommandRegistry()
    registry.register("/alpha")
    registry.register("/beta")
    registry.register("/gamma")

    assert registry.unregister("/beta") is True
    assert registry.exists("/beta") is False
    assert registry.unregister("/beta") is False

    removed = registry.unregister_many(["/alpha", "/missing", "/gamma"])
    assert removed == 2
    assert registry.all() == []
