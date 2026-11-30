"""Tests for the inter-extension communication demo headless CLI command."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SRC = (
    Path(__file__).resolve().parents[4]
    / "examples"
    / "extensions"
    / "inter-extension-communication-demo"
    / "src"
)


@pytest.fixture
def extension(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.syspath_prepend(str(_SRC))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    for name in [m for m in sys.modules if m.startswith(("inter_demo", "inter_extension"))]:
        monkeypatch.delitem(sys.modules, name, raising=False)
    from inter_extension_communication_demo.inter_extension_communication_demo_ext import (
        InterExtensionCommunicationDemoExtension,
    )

    return InterExtensionCommunicationDemoExtension()


def test_write_command_is_declared(extension) -> None:
    names = [command.name for command in extension.cli_commands({})]

    assert names == ["inter-extension-communication-demo:write"]


def test_write_creates_the_shared_file_and_reports_it(extension, tmp_path: Path) -> None:
    result = extension.cli_commands({})[0].invoke({})

    assert result.exit_code == 0
    written = Path(result.data["path"])
    assert written.is_file()
    assert written.is_relative_to(tmp_path)
    assert len(result.data["sha256"]) == 64
    assert result.data["sha256"] in result.text
