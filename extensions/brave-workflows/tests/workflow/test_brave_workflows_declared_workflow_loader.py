"""Tests for loading workflow files that extensions declare in their manifests."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from brave_workflows.workflow.brave_workflows_declared_workflow_loader import WorkflowsDeclaredWorkflowLoader


def _write_workflow(path: Path, workflow_id: str) -> None:
    path.write_text(
        "\n".join(
            [
                f"id: {workflow_id}",
                "name: Get running",
                "version: '1.0.0'",
                "specVersion: '0.8'",
                "start: StepOne",
                "states:",
                "  - name: StepOne",
                "    type: operation",
                "    actions:",
                "      - functionRef:",
                "          refName: helloAction",
                "    end: true",
                "functions:",
                "  - name: helloAction",
                "    operation: brave://capability/hello.snippets.preview",
            ]
        ),
        encoding="utf-8",
    )


@dataclass(frozen=True)
class _FakeManifest:
    files: tuple[Path, ...]

    def workflow_files(self) -> tuple[Path, ...]:
        return self.files


class _FakeRegistry:
    def __init__(self, manifests: dict[str, _FakeManifest]) -> None:
        self._manifests = manifests

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._manifests)

    def get(self, name: str) -> _FakeManifest:
        return self._manifests[name]


def test_declared_workflows_are_keyed_by_owner_and_local_id(tmp_path: Path) -> None:
    _write_workflow(tmp_path / "get-running.yaml", "get_running")
    registry = _FakeRegistry(
        {
            "dataforge": _FakeManifest((tmp_path / "get-running.yaml",)),
            "plain": _FakeManifest(()),
        }
    )

    declared = WorkflowsDeclaredWorkflowLoader().load(registry)

    assert tuple(declared) == ("dataforge:get_running",)
    assert declared["dataforge:get_running"].workflow_id == "dataforge:get_running"


def test_declared_workflow_ids_must_be_unique_inside_one_extension(tmp_path: Path) -> None:
    _write_workflow(tmp_path / "first.yaml", "get_running")
    _write_workflow(tmp_path / "second.yaml", "get_running")
    registry = _FakeRegistry(
        {"dataforge": _FakeManifest((tmp_path / "first.yaml", tmp_path / "second.yaml"))}
    )

    with pytest.raises(ValueError, match="duplicate workflow id 'get_running'"):
        WorkflowsDeclaredWorkflowLoader().load(registry)


def test_declared_workflow_local_id_must_not_contain_colon(tmp_path: Path) -> None:
    _write_workflow(tmp_path / "bad.yaml", "get:running")
    registry = _FakeRegistry({"dataforge": _FakeManifest((tmp_path / "bad.yaml",))})

    with pytest.raises(ValueError, match="must not contain ':'"):
        WorkflowsDeclaredWorkflowLoader().load(registry)
