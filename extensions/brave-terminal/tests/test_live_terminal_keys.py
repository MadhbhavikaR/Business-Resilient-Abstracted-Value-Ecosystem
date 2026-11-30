"""Key encoding for the live terminal view."""

from __future__ import annotations

import pytest
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_terminal_key_encoder import (
    encode_key,
)


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("enter", b"\r"),
        ("tab", b"\t"),
        ("shift+tab", b"\x1b[Z"),
        ("backspace", b"\x7f"),
        ("up", b"\x1b[A"),
        ("ctrl+c", b"\x03"),
        ("ctrl+a", b"\x01"),
        ("ctrl+space", b"\x00"),
    ],
)
def test_special_and_control_keys(key: str, expected: bytes) -> None:
    assert encode_key(key, None) == expected


def test_printable_character_is_utf8() -> None:
    assert encode_key("a", "a") == b"a"
    assert encode_key("é", "é") == "é".encode("utf-8")


def test_keys_without_terminal_meaning_return_none() -> None:
    assert encode_key("ctrl+1", None) is None
    assert encode_key("f12", None) is None
    assert encode_key("ctrl+shift+x", None) is None
    assert encode_key("\x07", "\x07") is None
