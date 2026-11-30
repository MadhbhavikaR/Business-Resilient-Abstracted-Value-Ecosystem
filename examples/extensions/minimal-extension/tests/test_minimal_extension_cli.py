"""Tests for the minimal-extension headless CLI command."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[4] / "examples" / "extensions" / "minimal-extension" / "src"


@pytest.fixture
def extension(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(_SRC))
    monkeypatch.delitem(sys.modules, "minimal_extension", raising=False)
    monkeypatch.delitem(sys.modules, "minimal_extension.extension", raising=False)
    from minimal_extension.extension import MinimalExtension

    return MinimalExtension()


def test_info_command_reports_name_and_version(extension) -> None:
    result = extension.cli_commands({})[0].invoke({})

    assert extension.cli_commands({})[0].name == "minimal-extension:info"
    assert result.exit_code == 0
    assert result.text == "minimal-extension 1.0.0"
    assert result.data == {"name": "minimal-extension", "version": "1.0.0"}
