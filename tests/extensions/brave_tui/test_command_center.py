"""Focused tests for command-center suggestion ranking."""

import pytest

from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_command_center_screen import (
    CommandCenterWidget,
)
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry


def test_suggest_ranks_fuzzy_subsequence_matches_before_looser_hits() -> None:
    registry = CommandRegistry()
    registry.register("/reload", description="Reload runtime")
    registry.register("/logout", description="Log out current provider")
    registry.register("/logs", description="Show logs")

    suggestions = registry.suggest("/rld", limit=3)
    names = [name for name, _desc in suggestions]

    assert names[0] == "/reload"
    assert "/logout" not in names


def test_suggest_can_match_descriptions_when_name_does_not_match() -> None:
    registry = CommandRegistry()
    registry.register("/status", description="Runtime health and version")
    registry.register("/logs", description="Diagnostic output")

    suggestions = registry.suggest("/health", limit=3)
    names = [name for name, _desc in suggestions]

    assert names[0] == "/status"


def test_command_center_supports_custom_argument_providers() -> None:
    widget = CommandCenterWidget(CommandRegistry())

    def _provider(command: str, suffix: str) -> list[tuple[str, str]]:
        if command != "/login":
            return []
        if suffix and not "copilot".startswith(suffix):
            return []
        return [("/login copilot", "Auth provider")]

    widget.register_argument_provider(_provider)
    suggestions = widget._argument_suggestions("/login", "co")

    assert suggestions[0] == ("/login copilot", "Auth provider")


def test_command_center_reads_default_bsml_config() -> None:
    widget = CommandCenterWidget(CommandRegistry())

    assert widget._command_input_model.placeholder == "/status or ?"
    assert widget._suggestion_rows == 5


def test_command_center_accepts_python_config_overrides() -> None:
    widget = CommandCenterWidget(
        CommandRegistry(),
        config_overrides={
            "data-input-placeholder": "/help",
            "data-suggestion-rows": "7",
        },
    )

    assert widget._command_input_model.placeholder == "/help"
    assert widget._suggestion_rows == 7


def test_command_center_rejects_invalid_row_override() -> None:
    with pytest.raises(ValueError, match="data-suggestion-rows"):
        CommandCenterWidget(
            CommandRegistry(),
            config_overrides={"data-suggestion-rows": "invalid"},
        )


def test_command_center_offers_registered_prefix_completions(monkeypatch) -> None:
    class _Runtime:
        def prefix_completions(self, raw: str) -> list[tuple[str, str]]:
            if not raw.startswith("!"):
                return []
            return [("!ls", "Shell command")]

    class _App:
        runtime = _Runtime()

    monkeypatch.setattr(CommandCenterWidget, "app", property(lambda self: _App()))
    widget = CommandCenterWidget(CommandRegistry())

    assert widget._is_suggestion_trigger("!l") is True
    assert widget._suggestions_for_query("!l") == [("!ls", "Shell command")]
    assert widget._is_suggestion_trigger("plain text") is False
