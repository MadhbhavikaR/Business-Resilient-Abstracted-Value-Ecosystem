"""Focused tests for command-center suggestion ranking."""

from tui_shell.command_center import CommandCenterWidget
from tui_shell.commands import CommandRegistry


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
