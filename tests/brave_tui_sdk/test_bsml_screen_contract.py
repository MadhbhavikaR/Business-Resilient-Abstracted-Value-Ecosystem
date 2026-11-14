"""Tests for BSML screen contract loader."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave_tui_sdk.bsml_screen_contract import BsmlScreenContract


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_local_bsml_values_override_fallback_values(tmp_path: Path) -> None:
    screen_file = tmp_path / "sample_screen.py"
    fallback_bsml = tmp_path / "shared.bsml"
    local_bsml = tmp_path / "sample.bsml"

    _write(screen_file, '"""placeholder"""')
    _write(
        fallback_bsml,
        (
            '<screen><section id="panel" data-key-dismiss="escape"></section>'
            '<text id="title">shared title</text><text id="hint">shared hint</text></screen>'
        ),
    )
    _write(
        local_bsml,
        (
            '<screen><section id="panel" data-key-dismiss="b"></section>'
            '<text id="title">local title</text><text id="local-only">local</text></screen>'
        ),
    )

    contract = BsmlScreenContract.from_screen_file(
        screen_file,
        fallback_bsml_files=(fallback_bsml,),
    )

    assert contract.screen_text_required("title") == "local title"
    assert contract.screen_text_required("hint") == "shared hint"
    assert contract.screen_text_required("local-only") == "local"
    assert contract.screen_attr_required("panel", "data-key-dismiss") == "b"


def test_required_css_text_uses_local_tcss_pair(tmp_path: Path) -> None:
    screen_file = tmp_path / "sample_screen.py"
    local_tcss = tmp_path / "sample.tcss"

    _write(screen_file, '"""placeholder"""')
    _write(local_tcss, "#sample { color: red; }")

    contract = BsmlScreenContract.from_screen_file(screen_file)

    assert contract.required_css_text() == "#sample { color: red; }"


def test_required_css_text_raises_when_missing(tmp_path: Path) -> None:
    screen_file = tmp_path / "sample_screen.py"
    _write(screen_file, '"""placeholder"""')
    contract = BsmlScreenContract.from_screen_file(screen_file)

    with pytest.raises(FileNotFoundError):
        contract.required_css_text()
