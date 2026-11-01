"""Mandatory checks for extension help documentation structure."""

from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _extension_dirs(root: Path) -> list[Path]:
    return sorted(
        path for path in root.iterdir() if path.is_dir() and (path / "extension.yaml").is_file()
    )


def _assert_help_index(extension_dir: Path) -> None:
    help_index = extension_dir / "resources" / "help" / "README.md"
    assert help_index.is_file(), f"missing help index: {help_index}"

    text = help_index.read_text(encoding="utf-8").strip()
    assert text.startswith("# "), f"help index must begin with a markdown heading: {help_index}"
    assert "- [" in text and ".md)" in text, (
        f"help index must include at least one markdown link entry: {help_index}"
    )


def test_foundational_extensions_have_help_indexes() -> None:
    for extension_dir in _extension_dirs(REPO / "extensions"):
        _assert_help_index(extension_dir)


def test_example_extensions_have_help_indexes() -> None:
    for extension_dir in _extension_dirs(REPO / "examples" / "extensions"):
        _assert_help_index(extension_dir)
