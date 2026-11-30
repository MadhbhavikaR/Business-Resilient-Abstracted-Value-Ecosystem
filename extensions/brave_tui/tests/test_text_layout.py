"""Tests for width-safe triplet text layout helpers."""

from brave_tui.tui_dashboard.brave_tui_text_layout_service import compose_triplet, trim_for_width


def test_trim_for_width_applies_ascii_ellipsis():
    assert trim_for_width("abcdef", 4) == "a..."
    assert trim_for_width("abcdef", 2) == "ab"


def test_trim_for_width_handles_single_character_width():
    assert trim_for_width("abcdef", 1) == "a"


def test_compose_triplet_preserves_width_and_alignment():
    line = compose_triplet("left", "center", "right", 40)
    assert len(line) == 40
    assert line.startswith("left")
    assert line.endswith("right")


def test_compose_triplet_handles_tight_width_without_crash():
    line = compose_triplet("very-long-left", "center", "very-long-right", 18)
    assert len(line) == 18
