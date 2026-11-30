"""Tests for the component playground headless CLI command."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[4] / "examples" / "extensions" / "component-playground" / "src"


@pytest.fixture
def extension(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(_SRC))
    for name in [m for m in sys.modules if m.startswith(("component_playground", "playground_"))]:
        monkeypatch.delitem(sys.modules, name, raising=False)
    from component_playground.component_playground import ComponentPlaygroundExtension

    return ComponentPlaygroundExtension()


def test_components_command_is_declared(extension) -> None:
    names = [command.name for command in extension.cli_commands({})]

    assert names == ["component-playground:components"]


def test_components_lists_each_documented_component(extension) -> None:
    command = extension.cli_commands({})[0]

    result = command.invoke({})

    assert result.exit_code == 0
    types = [item["component_type"] for item in result.data["components"]]
    assert types
    assert len(types) == len(set(types))
    assert all(item["usecases"] for item in result.data["components"])
