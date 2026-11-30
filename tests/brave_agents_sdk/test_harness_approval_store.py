"""Tests for the BRAVE-owned store of permissions that the user approved with "always"."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from brave_agents_sdk import HarnessApprovalStore, HarnessError


@pytest.fixture
def approvals_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path / "brave-home"))
    return tmp_path / "brave-home" / "agents" / "approvals.json"


def test_add_then_is_approved_round_trips_through_the_file(approvals_file: Path) -> None:
    store = HarnessApprovalStore()

    store.add("copilot", "Run shell")

    assert HarnessApprovalStore().is_approved("copilot", "Run shell")
    assert not HarnessApprovalStore().is_approved("copilot", "Write file")
    assert json.loads(approvals_file.read_text(encoding="utf-8")) == {"approvals": {"copilot": ["Run shell"]}}


def test_clear_removes_one_harness_and_keeps_the_others(approvals_file: Path) -> None:
    store = HarnessApprovalStore()
    store.add("copilot", "Run shell")
    store.add("other", "Run shell")

    removed = store.clear("copilot")

    assert removed == 1
    assert not store.is_approved("copilot", "Run shell")
    assert store.is_approved("other", "Run shell")


def test_corrupt_file_raises_an_error_that_names_the_file_and_the_fix(approvals_file: Path) -> None:
    approvals_file.parent.mkdir(parents=True)
    approvals_file.write_text("{not json", encoding="utf-8")

    with pytest.raises(HarnessError, match=r"approvals\.json.*fix:"):
        HarnessApprovalStore().is_approved("copilot", "Run shell")


def test_wrong_shape_raises_an_error_instead_of_allowing(approvals_file: Path) -> None:
    approvals_file.parent.mkdir(parents=True)
    approvals_file.write_text(json.dumps({"approvals": {"copilot": "Run shell"}}), encoding="utf-8")

    with pytest.raises(HarnessError, match="corrupt"):
        HarnessApprovalStore().is_approved("copilot", "Run shell")
