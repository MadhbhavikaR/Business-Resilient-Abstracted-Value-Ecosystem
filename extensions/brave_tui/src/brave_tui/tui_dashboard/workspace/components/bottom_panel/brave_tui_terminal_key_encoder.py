"""Turns Textual key events into the bytes a terminal program expects."""

from __future__ import annotations

_SPECIAL_KEYS: dict[str, bytes] = {
    "enter": b"\r",
    "tab": b"\t",
    "shift+tab": b"\x1b[Z",
    "backspace": b"\x7f",
    "escape": b"\x1b",
    "up": b"\x1b[A",
    "down": b"\x1b[B",
    "right": b"\x1b[C",
    "left": b"\x1b[D",
    "home": b"\x1b[H",
    "end": b"\x1b[F",
    "pageup": b"\x1b[5~",
    "pagedown": b"\x1b[6~",
    "insert": b"\x1b[2~",
    "delete": b"\x1b[3~",
    "f1": b"\x1bOP",
    "f2": b"\x1bOQ",
    "f3": b"\x1bOR",
    "f4": b"\x1bOS",
    "ctrl+space": b"\x00",
    "ctrl+@": b"\x00",
}


def encode_key(key: str, character: str | None) -> bytes | None:
    """Return the bytes for one key press, or None when the key has no terminal meaning."""
    special = _SPECIAL_KEYS.get(key)
    if special is not None:
        return special
    if key.startswith("ctrl+") and len(key) == len("ctrl+x"):
        letter = key[-1]
        if "a" <= letter <= "z":
            return bytes([ord(letter) - ord("a") + 1])
        return None
    if character and character.isprintable():
        return character.encode("utf-8")
    return None
