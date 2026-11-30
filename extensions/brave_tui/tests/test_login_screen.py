"""Tests for login screen configuration behavior."""

from brave_tui.tui_dashboard.workspace.components.login.brave_tui_login_screen import LoginScreen
from textual.events import Key


def test_login_screen_reads_bsml_default_escape_key() -> None:
    screen = LoginScreen(requires_confirmation=False)

    assert screen._escape_key == "escape"


def test_login_screen_typed_b_does_not_dismiss_the_screen() -> None:
    screen = LoginScreen(requires_confirmation=False)
    dismissed: list[object] = []
    screen.dismiss = lambda result=None: dismissed.append(result)
    event = Key("b", "b")

    screen.on_key(event)

    assert dismissed == []


def test_login_screen_accepts_python_escape_override() -> None:
    screen = LoginScreen(
        requires_confirmation=False,
        config_overrides={"data-key-escape": "ctrl+c"},
    )

    assert screen._escape_key == "ctrl+c"
