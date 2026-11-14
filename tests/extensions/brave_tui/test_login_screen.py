"""Tests for login screen configuration behavior."""

from brave_tui.tui_dashboard.workspace.components.login.brave_tui_login_screen import LoginScreen


def test_login_screen_reads_bsml_default_keys() -> None:
    screen = LoginScreen(requires_confirmation=False)

    assert screen._dismiss_key == "b"
    assert screen._escape_key == "escape"


def test_login_screen_accepts_python_key_overrides() -> None:
    screen = LoginScreen(
        requires_confirmation=False,
        config_overrides={
            "data-key-dismiss": "q",
            "data-key-escape": "ctrl+c",
        },
    )

    assert screen._dismiss_key == "q"
    assert screen._escape_key == "ctrl+c"
